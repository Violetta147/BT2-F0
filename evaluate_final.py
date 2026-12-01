"""Evaluate the saved AMDF model against the teacher's three-number labels.

Both sets use the same frozen model. This command never fits a model.
Run from the submission folder: python evaluate_final.py
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import f0_amdf
import f0_project

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "exam_input" if (ROOT / "data" / "exam_input" / "TinHieuKiemThu").is_dir() else ROOT / "data"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect_set(folder):
    wavs = sorted(folder.glob("*.wav"))
    if not wavs:
        raise ValueError(f"Không có WAV trong {folder}")
    hashes = {}
    for wav in wavs:
        _, labels = f0_project.read_lab(wav.with_suffix(".lab"))
        for key in ("F0mean", "F0std", "F0num"):
            if key not in labels or labels[key] <= 0:
                raise ValueError(f"{wav.with_suffix('.lab')}: thiếu {key} dương để tính MAPE")
        hashes[wav.name] = digest(wav)
    return hashes


def score(rows):
    output = []
    for name, row in rows.items():
        pred = {"F0mean": row["F0mean"], "F0std": row["F0std"], "F0num": row["n_F0"]}
        ref = {"F0mean": row["reference_mean"], "F0std": row["reference_std"], "F0num": row["reference_num"]}
        if any(v is None for v in pred.values()):
            raise ValueError(f"{name}: không có F0 hợp lệ để tính đủ ba sai số")
        errors = {key: 100 * abs(pred[key] - ref[key]) / abs(ref[key]) for key in pred}
        output.append(dict(file=name, predicted=pred, reference=ref,
                           ape_percent=errors, average_mape_percent=sum(errors.values()) / 3))
    mape = sum(row["average_mape_percent"] for row in output) / len(output)
    return dict(rows=output, set_mape_percent=mape, mape_rounded_0_decimals=round(mape),
                accuracy_percent=100 - mape, grade_10_one_decimal=round((100 - mape) / 10, 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train-dir", type=Path, default=DATA / "TinHieuHuanLuyen")
    parser.add_argument("--test-dir", type=Path, default=DATA / "TinHieuKiemThu")
    parser.add_argument("--model", type=Path, default=ROOT / "results/development/model.json")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "ket_qua_danh_gia")
    args = parser.parse_args()
    train_hashes, test_hashes = inspect_set(args.train_dir), inspect_set(args.test_dir)
    duplicate_audio = set(train_hashes.values()) & set(test_hashes.values())
    if duplicate_audio:
        raise ValueError("Train và test chứa WAV trùng nội dung. Kiểm tra lại hai thư mục trước khi chấm.")
    model_hash = digest(args.model)
    model = json.loads(args.model.read_text(encoding="utf-8"))
    output = {"formula": "APE%=100*abs(pred-ref)/abs(ref); file MAPE=mean(3 APE); set MAPE=mean(file MAPE)",
              "model_sha256": model_hash,
              "training_method": "Mô hình đã học từ nhãn theo thời gian của train cũ; giữ nguyên khi đánh giá nhãn mới.",
              "training_score_kind": "Dự đoán trên tập đã dùng để học mô hình, không phải kiểm tra chéo.",
              "sets": {}}
    for key, folder, hashes in (("train", args.train_dir, train_hashes), ("test", args.test_dir, test_hashes)):
        dest = args.output_dir / key
        f0_amdf.run(model, test_dir=folder, output_dir=dest)
        raw = json.loads((dest / "ket_qua.json").read_text(encoding="utf-8"))["test"]
        output["sets"][key] = dict(**score(raw), wav_sha256=hashes,
                                   label_source="F0mean/F0std/F0num trực tiếp từ .lab chính thức")
    if digest(args.model) != model_hash:
        raise RuntimeError("Mô hình bị thay đổi trong quá trình đánh giá")
    target = args.output_dir / "mape_train_test.json"
    target.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    for key, values in output["sets"].items():
        print(f"{key.upper()}: Avg MAPE={values['set_mape_percent']:.6f}%; "
              f"nhập Sheets (0 chữ số thập phân)={values['mape_rounded_0_decimals']}")
    print(f"Điểm quy đổi TEST: {output['sets']['test']['grade_10_one_decimal']:.1f}/10")
    print(f"Chi tiết: {target.resolve()}")


if __name__ == "__main__":
    main()
