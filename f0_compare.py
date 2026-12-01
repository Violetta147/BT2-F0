"""Compare ACF, AMDF and real cepstrum with train-only calibration.

python f0_compare.py all       # train/calibrate, freeze, evaluate both sets
python f0_compare.py evaluate  # reuse saved models; no fitting
python f0_compare.py predict --input-dir PATH  # WAV-only inference
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
from pathlib import Path
from time import perf_counter
import warnings

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.io.wavfile import WavFileWarning
from scipy.ndimage import median_filter
from scipy.special import expit

import experiments_classifier as clf
import f0_amdf
import f0_methods as methods
import f0_project as core

ROOT = Path(__file__).resolve().parent
OFFICIAL = ROOT / 'data/exam_input'
DEFAULT_OUT = ROOT / 'results/comparison'
COLORS = dict(acf='#2864a0', amdf='#cb6541', cepstrum='#238268')
BASE = dict(score_smooth=5, mask_smooth=5, pitch_smooth=3,
            local_octave_width=5, local_octave_ratio=1.6,
            viterbi_emission=.01, viterbi_transition=.2,
            class_weight='none', l2_regularization=.001)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')


def save_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def summary(f):
    valid = f[np.isfinite(f)]
    return dict(F0mean=float(valid.mean()) if len(valid) else None,
                F0std=float(valid.std()) if len(valid) else None, F0num=int(len(valid)))


def compare_summary(predicted, reference):
    errors = {key: (100 * abs(predicted[key] - reference[key]) / abs(reference[key])
                    if predicted[key] is not None else None)
              for key in ('F0mean', 'F0std', 'F0num')}
    mape = float(np.mean(list(errors.values()))) if all(v is not None for v in errors.values()) else None
    return dict(predicted=predicted, reference=reference, ape_percent=errors, average_mape_percent=mape)


def read_reference(wav):
    _, ref = core.read_lab(wav.with_suffix('.lab'))
    for key in ('F0mean', 'F0std', 'F0num'):
        if key not in ref or not np.isfinite(ref[key]) or ref[key] <= 0:
            raise ValueError(f'{wav.with_suffix(".lab")}: missing positive {key}')
    return {k: ref[k] for k in ('F0mean', 'F0std', 'F0num')}


def wavs(folder):
    files = sorted(folder.glob('*.wav'))
    if not files:
        raise ValueError(f'No WAV files: {folder}')
    return files


def calibrate(records, omit, config):
    # Same two features, objective, regularization and threshold search for all methods.
    fitted = clf.fit(records, omit, config['score_smooth'],
                     config['class_weight'], config['l2_regularization'])
    if not all(np.isfinite(v).all() for v in fitted[:3]) or np.any(fitted[2] <= 0):
        raise ValueError('Training produced non-finite coefficients or a constant feature.')
    return f0_amdf.serialize_fit(fitted)


def predict(z, fitted, config, postprocess=True):
    b, mu, sd, threshold = f0_amdf.deserialize_fit(fitted)
    p = expit(np.clip((clf.features(z, config['score_smooth']) - mu) / sd @ b[:-1] + b[-1], -50, 50))
    p[z['e'] <= 1e-12] = 0.
    if not postprocess:
        return np.where(p >= threshold, z['f'], np.nan), p
    f = clf.predict(z, (b, mu, sd, threshold), config['score_smooth'], config['mask_smooth'],
                    config['pitch_smooth'], config['local_octave_width'],
                    config['local_octave_ratio'], 0., config['viterbi_emission'],
                    config['viterbi_transition'])
    return f, p


def detection(z, f):
    truth = z['label'] == 'v'
    mask = np.isfinite(f)
    tp, fp, fn = int(sum(truth & mask)), int(sum(~truth & mask)), int(sum(truth & ~mask))
    return dict(tp=tp, fp=fp, fn=fn, f1=2 * tp / max(2 * tp + fp + fn, 1))


def config_grid():
    # 32 postprocessing configurations per candidate variant; frame/hop/range fixed.
    for ss, ms, ps, ow, vt in itertools.product((3, 5), (3, 5), (1, 3), (0, 5), (0., .2)):
        yield dict(BASE, score_smooth=ss, mask_smooth=ms, pitch_smooth=ps,
                   local_octave_width=ow, viterbi_emission=.01 if vt else 0., viterbi_transition=vt)


def train(args):
    output = args.output_dir
    old_files, new_files = wavs(args.train_label_dir), wavs(args.train_dir)
    if {p.stem for p in old_files} != {p.stem for p in new_files}:
        raise ValueError('Old/new train do not contain the same file names.')
    source_hashes = {}
    inputs = {}
    for path in old_files:
        official = args.train_dir / path.name
        if sha(path) != sha(official):
            raise ValueError(f'Old/new train WAV differs: {path.name}; cannot transfer timestamps.')
        spans, _ = core.read_lab(path.with_suffix('.lab'))
        if not spans:
            raise ValueError(f'Training requires historical v/uv/sil timestamps: {path}')
        fs, x = core.read_wav(path)
        inputs[path.stem] = (fs, x, spans, read_reference(official))
        source_hashes[path.stem] = dict(wav=sha(path), historical_lab=sha(path.with_suffix('.lab')),
                                       official_lab=sha(official.with_suffix('.lab')))
    trials_csv = []
    for method in methods.METHODS:
        start = perf_counter()
        print(f'[{method.upper()}] extracting historical training features...', flush=True)
        variants = methods.candidate_grid(method)
        datasets = []
        trials = []
        for variant_id, candidate_settings in enumerate(variants):
            records = {}
            for name, (fs, x, spans, ref) in inputs.items():
                z = methods.extract(x, fs, method, settings=candidate_settings)
                z['label'] = np.array([core.label_at(t, spans) for t in z['t']])
                z['reference'] = ref
                records[name] = z
            datasets.append(records)
            fits = {ss: {name: calibrate(records, name, dict(BASE, score_smooth=ss))
                         for name in records} for ss in (3, 5)}
            for cfg in config_grid():
                trial_id = len(trials)
                folds = []
                for name, z in records.items():
                    f, _ = predict(z, fits[cfg['score_smooth']][name], cfg)
                    measured = compare_summary(summary(f), z['reference'])
                    folds.append(dict(file=name, **measured, **detection(z, f)))
                mapes = [f['average_mape_percent'] for f in folds]
                if any(v is None for v in mapes):
                    raise ValueError(f'{method}: configuration produced an empty voiced prediction.')
                trial = dict(id=trial_id, variant=variant_id, candidate_settings=candidate_settings,
                             config=cfg, folds=folds, macro_mape_percent=float(np.mean(mapes)),
                             macro_f1=float(np.mean([f['f1'] for f in folds])))
                trials.append(trial)
                trials_csv.append(dict(method=method, trial=trial_id, variant=variant_id,
                                       candidate_settings=json.dumps(candidate_settings, sort_keys=True), **cfg,
                                       cv_mape_percent=trial['macro_mape_percent'], cv_f1=trial['macro_f1']))
            print(f'[{method.upper()}] train variant {variant_id+1}/{len(variants)} complete', flush=True)
        best = min(trials, key=lambda t: (t['macro_mape_percent'], -t['macro_f1'], t['id']))
        controlled = next(t for t in trials if t['config'] == BASE and t['variant']==0)
        models = {}
        for mode, trial in (('controlled', controlled), ('selected', best)):
            cfg = trial['config']
            records = datasets[trial['variant']]
            fitted = calibrate(records, None, cfg)
            features = np.concatenate([clf.features(z, cfg['score_smooth']) for z in records.values()])
            labels = np.concatenate([z['label'] for z in records.values()])
            stats = {}
            for tag in ('v', 'uv', 'sil'):
                v = features[labels == tag]
                stats[tag] = dict(count=len(v), mean=v.mean(0).tolist(), std=v.std(0).tolist())
            models[mode] = dict(config=cfg, candidate_settings=trial['candidate_settings'], fit=fitted,
                                training_feature_distribution=stats,
                                cv_mape_percent=trial['macro_mape_percent'], cv_f1=trial['macro_f1'], cv_folds=trial['folds'])
        model = dict(schema_version=1, method=method, frame_ms=25, hop_ms=10, fmin=70, fmax=400,
                     implementation_sha256={p: sha(ROOT/p) for p in ('f0_methods.py','f0_project.py','experiments_classifier.py')},
                     calibration=dict(selection='minimum macro MAPE on four leave-one-file-out train folds; F1 breaks ties',
                                      configurations_per_method=len(trials), historical_label_dir=str(args.train_label_dir.resolve()),
                                      official_summary_dir=str(args.train_dir.resolve()), source_sha256=source_hashes,
                                      note='CV is used for hyperparameter selection, not a nested unbiased performance estimate.'),
                     modes=models, trials=trials)
        save_json(output / 'models' / f'{method}.json', model)
        export_training_diagnostics(method, datasets[best['variant']], models['selected'], output)
        print(f'[{method.upper()}] saved: train CV MAPE={best["macro_mape_percent"]:.3f}%, '
              f'F1={best["macro_f1"]:.4f}; {perf_counter()-start:.1f}s', flush=True)
    save_csv(output / 'train_cv_trials.csv', trials_csv)
    print('All three models frozen. Test WAV/LAB have not been opened by training.', flush=True)


def load_models(output):
    models = {}
    for method in methods.METHODS:
        path = output / 'models' / f'{method}.json'
        if not path.is_file():
            raise ValueError(f'Missing {path}; run python f0_compare.py train first.')
        model = json.loads(path.read_text(encoding='utf-8'))
        if model['method'] != method:
            raise ValueError(f'Model method mismatch: {path}')
        for filename, expected in model['implementation_sha256'].items():
            if sha(ROOT/filename) != expected:
                raise ValueError(f'Implementation changed since calibration: {filename}; retrain explicitly.')
        models[method] = model
    return models


def export_training_diagnostics(method, records, state, output):
    feature_values = np.concatenate([clf.features(z, state['config']['score_smooth']) for z in records.values()])
    labels = np.concatenate([z['label'] for z in records.values()])
    probability = np.concatenate([predict(z, state['fit'], state['config'])[1] for z in records.values()])
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for tag, color in (('v','#238268'),('uv','#cb6541'),('sil','#607d8b')):
        mask = labels == tag
        axes[0].hist(feature_values[mask, 0], bins=25, alpha=.45, density=True, label=f'{tag}: {sum(mask)}', color=color)
        axes[1].hist(probability[mask], bins=np.linspace(0,1,26), alpha=.45, density=True, label=tag, color=color)
    axes[0].set(xlabel='Đặc trưng độ tuần hoàn đã làm mượt', ylabel='Mật độ', title=f'{method.upper()} — train cũ')
    axes[1].axvline(state['fit']['probability_threshold'], ls='--', color='black',
                   label=f'T = {state["fit"]["probability_threshold"]:.3f}')
    axes[1].set(xlabel='P(voiced)', ylabel='Mật độ', title='Mô hình học trên toàn bộ train')
    for ax in axes:
        ax.legend(fontsize=8)
    fig.tight_layout()
    destination = output/'training'/f'{method}_distribution.png'
    destination.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destination, dpi=150); plt.close(fig)
    grid = np.linspace(.15,.85,141)
    truth = labels == 'v'
    rows = []
    for threshold in grid:
        mask = probability >= threshold
        tp, fp, fn = int(sum(mask&truth)), int(sum(mask&~truth)), int(sum(~mask&truth))
        rows.append(dict(threshold=float(threshold), tp=tp, fp=fp, fn=fn,
                         train_f1=2*tp/max(2*tp+fp+fn,1)))
    save_csv(output/'training'/f'{method}_threshold_survey.csv', rows)


def export_contour(path, fs, x, records, destination, mode):
    fig, axes = plt.subplots(4, 1, figsize=(12, 8), sharex=True)
    axes[0].plot(np.arange(len(x))/fs, x, lw=.5, color='#34495e')
    axes[0].set(ylabel='Biên độ', title=f'{path.stem} — {mode} — waveform + 3 F0 contours')
    for ax, method in zip(axes[1:], methods.METHODS):
        z, data = records[method]
        ax.plot(z['t'], data[mode]['final'], '.-', lw=.7, ms=2, color=COLORS[method])
        ax.set(ylabel=f'{method.upper()}\nF0 (Hz)', ylim=(60, 420))
        ax.grid(alpha=.15)
    axes[-1].set_xlabel('Thời gian (s)')
    fig.tight_layout()
    destination.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destination, dpi=150)
    plt.close(fig)


def export_frames(path, records, destination):
    t = records['acf'][0]['t']
    columns = {'time_s': t}
    for method, (z, data) in records.items():
        assert np.array_equal(t, z['t'])
        for mode in ('controlled', 'selected'):
            columns[f'{method}_{mode}_candidate_Hz'] = data[mode]['candidate']
            columns[f'{method}_{mode}_strength'] = data[mode]['strength']
            columns[f'{method}_{mode}_P_voiced'] = data[mode]['probability']
            columns[f'{method}_{mode}_voiced_before_post_Hz'] = data[mode]['before']
            columns[f'{method}_{mode}_final_Hz'] = data[mode]['final']
    save_csv(destination, [{key: (float(v[i]) if np.isfinite(v[i]) else '') for key, v in columns.items()}
                           for i in range(len(t))])


def evaluate_folder(folder, output, models, split, need_labels=True):
    rows = []
    for path in wavs(folder):
        fs, x = core.read_wav(path)
        records = {}
        for method, model in models.items():
            data = {}
            extracted = {}
            for mode, state in model['modes'].items():
                key = json.dumps(state['candidate_settings'], sort_keys=True)
                if key not in extracted:
                    start = perf_counter()
                    z = methods.extract(x, fs, method, model['frame_ms'], model['hop_ms'], state['candidate_settings'])
                    extracted[key] = z, perf_counter() - start
                z, extraction_seconds = extracted[key]
                start = perf_counter()
                before, probability = predict(z, state['fit'], state['config'], postprocess=False)
                final, _ = predict(z, state['fit'], state['config'])
                seconds = extraction_seconds + perf_counter() - start
                data[mode] = dict(before=before, final=final, probability=probability, seconds=seconds,
                                  candidate=z['f'], strength=z['s'])
            records[method] = (z, data)
        # Ground truth is read only after all predictions for this WAV are complete.
        reference = read_reference(path) if need_labels else None
        for method, (z, data) in records.items():
            for mode in ('controlled', 'selected'):
                for stage, f in (('before_post', data[mode]['before']), ('final', data[mode]['final'])):
                    row = dict(split=split, file=path.stem, method=method, mode=mode, stage=stage,
                               predicted=summary(f), inference_seconds=data[mode]['seconds'],
                               audio_seconds=len(x)/fs, n_frames=len(z['t']))
                    if reference:
                        row.update(compare_summary(row['predicted'], reference))
                    rows.append(row)
        for mode in ('controlled', 'selected'):
            export_contour(path, fs, x, records, output / split / mode / f'{path.stem}.png', mode)
        export_frames(path, records, output / split / 'frames' / f'{path.stem}.csv')
        print(f'[{split}] {path.name}: completed all three methods', flush=True)
    return rows


def export_examples(args, output, mode='controlled'):
    path = args.train_dir / 'studio_M1.wav'
    old_lab = args.train_label_dir / 'studio_M1.lab'
    if not path.is_file() or not old_lab.is_file():
        return
    if sha(path) != sha(args.train_label_dir / path.name):
        raise ValueError('Example historical label/WAV mismatch.')
    spans, _ = core.read_lab(old_lab)
    models = load_models(output)
    frame_file = output/'train/frames/studio_M1.csv'
    with frame_file.open(encoding='utf-8-sig', newline='') as stream:
        stored_frames = list(csv.DictReader(stream))
    example_rows = []
    fs, x = core.read_wav(path)
    n, hop = round(.025*fs), round(.010*fs)
    for tag, requested in (('v', 1.02), ('uv', .89)):
        centers = np.arange(n//2, len(x)-(n-n//2)+1, hop)
        center = int(centers[np.argmin(abs(centers/fs-requested))])
        if core.label_at(center/fs, spans) != tag:
            raise ValueError('Example timestamp is not consistent with historical labels.')
        frame = x[center-n//2:center-n//2+n]
        fig, axes = plt.subplots(4, 1, figsize=(11, 9))
        axes[0].plot(np.arange(n)/fs*1000, frame-frame.mean(), lw=.8)
        axes[0].set(xlabel='Thời gian trong khung (ms)', ylabel='Biên độ',
                    title=f'studio_M1 — {mode} — nhãn {tag} từ LAB cũ, tâm {center/fs:.4f} s')
        for ax, method in zip(axes[1:], methods.METHODS):
            d = methods.frame_curve(frame, fs, method, models[method]['modes'][mode]['candidate_settings'])
            stored = min(stored_frames,key=lambda r:abs(float(r['time_s'])-center/fs))
            np.testing.assert_allclose(d['f0'],float(stored[f'{method}_{mode}_candidate_Hz']))
            example_rows.append(dict(historical_label=tag, time_s=center/fs, method=method, mode=mode,
                                     candidate_Hz=d['f0'], probability_voiced=stored[f'{method}_{mode}_P_voiced'],
                                     final_Hz=stored[f'{method}_{mode}_final_Hz']))
            axis = np.arange(len(d['curve']))/fs*1000
            ax.plot(axis, d['curve'], color=COLORS[method], lw=.9)
            ax.axvspan(2.5, 1000/70, alpha=.1, color=COLORS[method])
            ax.axvline(d['lag']/fs*1000, ls='--', color='black', lw=.7)
            ax.plot(d['index']/fs*1000, d['curve'][d['index']], 'o', color=COLORS[method])
            ax.set(xlim=(0, 15), ylabel=method.upper(),
                   xlabel='Quefrency (ms)' if method=='cepstrum' else 'Độ trễ (ms)',
                   title=f'F0 ứng viên = {d["f0"]:.2f} Hz (chưa quyết định V/không V)')
            if method == 'cepstrum':
                # c[0] is log magnitude/energy, not a pitch peak. Keep it from
                # flattening the useful 2.5–14.286 ms region on the y-axis.
                band = d['curve'][d['minlag']:d['maxlag']+1]
                pad = max(float(np.ptp(band))*.15, 1e-4)
                ax.set(xlim=(2.5,1000/70), ylim=(float(band.min())-pad,float(band.max())+pad))
        fig.tight_layout()
        suffix = '' if mode=='controlled' else '_selected'
        target = output / 'examples' / f'curves_{tag}{suffix}.png'
        target.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(target, dpi=150)
        plt.close(fig)
    save_csv(output/'examples'/f'predictions_{mode}.csv',example_rows)


def aggregate(rows):
    output = []
    for split, mode, method, stage in itertools.product(('train', 'test'), ('controlled', 'selected'), methods.METHODS, ('before_post', 'final')):
        group = [r for r in rows if (r['split'], r['mode'], r['method'], r['stage']) == (split, mode, method, stage)]
        if not group:
            continue
        values = [r['average_mape_percent'] for r in group]
        valid = all(v is not None for v in values)
        mape = float(np.mean(values)) if valid else None
        output.append(dict(split=split, mode=mode, method=method, stage=stage, n_files=len(group),
                           MAPE_F0mean_percent=float(np.mean([r['ape_percent']['F0mean'] for r in group])) if valid else None,
                           MAPE_F0std_percent=float(np.mean([r['ape_percent']['F0std'] for r in group])) if valid else None,
                           MAPE_F0num_percent=float(np.mean([r['ape_percent']['F0num'] for r in group])) if valid else None,
                           average_mape_percent=mape, rounded_mape=round(mape) if valid else None,
                           inference_seconds=sum(r['inference_seconds'] for r in group)))
    return output


def evaluate(args):
    models = load_models(args.output_dir)
    model_hashes = {method: sha(args.output_dir/'models'/f'{method}.json') for method in methods.METHODS}
    files = {split: wavs(folder) for split, folder in (('train', args.train_dir), ('test', args.test_dir))}
    hashes = {split: {p.name: sha(p) for p in paths} for split, paths in files.items()}
    if set(hashes['train'].values()) & set(hashes['test'].values()):
        raise ValueError('Train/test contain identical audio.')
    for model in models.values():
        trained = model['calibration']['source_sha256']
        if {name+'.wav': meta['wav'] for name, meta in trained.items()} != hashes['train']:
            raise ValueError('Evaluation train WAV differs from the calibration set.')
        for path in files['train']:
            if sha(path.with_suffix('.lab')) != trained[path.stem]['official_lab']:
                raise ValueError('Official training summaries changed since calibration; retrain explicitly.')
    rows = []
    for split, folder in (('train', args.train_dir), ('test', args.test_dir)):
        rows.extend(evaluate_folder(folder, args.output_dir, models, split))
    result = dict(schema_version=1, model_sha256=model_hashes, dataset_sha256=hashes,
                  protocol=dict(frame_ms=25, hop_ms=10, fmin=70, fmax=400,
                                controlled='Same fixed hyperparameters for all methods; separate logistic fits.',
                                selected='Four candidate variants x 32 postprocessing configurations = 128 train-only LOFO trials per method.',
                                train='In-sample predictions from the final all-train fits.',
                                test='Official F2/M2 audio; already consulted during previous project development, not blind.',
                                ground_truth='New three-number LAB; no frame-level pitch accuracy can be measured.',
                                timing='Feature extraction + both pre/post prediction calls; one run, not a benchmark.'),
                  summary=aggregate(rows), per_file=rows)
    save_json(args.output_dir / 'comparison.json', result)
    save_csv(args.output_dir / 'summary.csv', result['summary'])
    flat = []
    for row in rows:
        flat.append({**{k: row[k] for k in ('split','file','method','mode','stage')},
                     **{f'pred_{k}':v for k,v in row['predicted'].items()},
                     **{f'ref_{k}':v for k,v in row['reference'].items()},
                     **{f'APE_{k}_percent':v for k,v in row['ape_percent'].items()},
                     'average_mape_percent': row['average_mape_percent']})
    save_csv(args.output_dir / 'per_file.csv', flat)
    export_examples(args, args.output_dir)
    export_examples(args, args.output_dir, 'selected')
    export_summary_plot(result['summary'], args.output_dir / 'mape_comparison.png')
    for method, model in models.items():
        assert sha(args.output_dir/'models'/f'{method}.json') == model_hashes[method]
    for mode in ('controlled', 'selected'):
        print(f'\n{mode.upper()} — final output:')
        for method in methods.METHODS:
            group = {r['split']: r for r in result['summary'] if r['mode']==mode and r['method']==method and r['stage']=='final'}
            print(f'{method.upper():9} TRAIN {group["train"]["average_mape_percent"]:.6f}% '
                  f'TEST {group["test"]["average_mape_percent"]:.6f}%')
    print(f'\nResults: {args.output_dir.resolve()}')


def export_summary_plot(rows, target):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    for ax, mode in zip(axes, ('controlled', 'selected')):
        for i, split in enumerate(('train','test')):
            values = [next(r['average_mape_percent'] for r in rows if r['method']==m and r['split']==split and r['mode']==mode and r['stage']=='final') for m in methods.METHODS]
            bars = ax.bar(np.arange(3)+(i-.5)*.35, values, width=.35, label=split.upper())
            ax.bar_label(bars, fmt='%.2f', fontsize=8, padding=3)
        ax.set(xticks=np.arange(3), xticklabels=[m.upper() for m in methods.METHODS], title=mode,
               ylabel='Average MAPE (%) — thấp hơn tốt hơn')
        ax.legend(); ax.margins(y=.2)
    fig.tight_layout(); fig.savefig(target, dpi=160); plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('all','train','evaluate','predict'), nargs='?', default='all')
    parser.add_argument('--train-label-dir', type=Path, default=ROOT/'data/TinHieuHuanLuyen')
    parser.add_argument('--train-dir', type=Path, default=OFFICIAL/'TinHieuHuanLuyen')
    parser.add_argument('--test-dir', type=Path, default=OFFICIAL/'TinHieuKiemThu')
    parser.add_argument('--output-dir', type=Path, default=DEFAULT_OUT)
    parser.add_argument('--input-dir', type=Path)
    args = parser.parse_args()
    warnings.filterwarnings('ignore', message='Chunk.*', category=WavFileWarning)
    # Protect the previously submitted AMDF model on every entry point.
    frozen = ROOT/'results/development/model.json'
    before = sha(frozen) if frozen.is_file() else None
    if args.command in ('all','train'):
        train(args)
    if args.command in ('all','evaluate'):
        evaluate(args)
    if args.command == 'predict':
        if args.input_dir is None:
            parser.error('predict requires --input-dir')
        rows = evaluate_folder(args.input_dir, args.output_dir, load_models(args.output_dir), 'prediction', False)
        save_json(args.output_dir/'prediction'/'predictions.json', rows)
    if before is not None:
        assert sha(frozen) == before, 'Original AMDF model was modified.'


if __name__ == '__main__':
    main()
