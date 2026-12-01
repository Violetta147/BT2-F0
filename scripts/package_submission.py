"""Build a self-contained group handoff from the canonical project files."""
from pathlib import Path
import hashlib
import shutil
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
DIST=ROOT/'.dist'
DIST.mkdir(exist_ok=True)
GROUP=DIST/'Nhom_Dat_Quan_Danh'

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def include():
    for name in ('f0_compare.py','f0_methods.py','f0_project.py',
                 'experiments_classifier.py','f0_amdf.py','evaluate_final.py',
                 'requirements.txt','README.md','CHAY_NGAY.bat','CAI_THU_VIEN.bat'):
        yield ROOT/name
    for folder in ('data','docs','tests','scripts','results/comparison',
                   'results/development','results/trung_gian','results/phan_tich_sai_so'):
        for p in sorted((ROOT/folder).rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts and 'prediction' not in p.parts:
                yield p
    yield ROOT/'presentation/BT2_ACF_AMDF_Cepstrum.pptx'

def build():
    sources=list(include())
    if not all(p.is_file() for p in sources):raise FileNotFoundError('Submission source missing')
    with tempfile.TemporaryDirectory(prefix='package-',dir=DIST) as tmp:
        staged=Path(tmp)/'BT2_Dat_Quan'
        for p in sources:
            target=staged/p.relative_to(ROOT)
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(p,target)
            assert digest(p)==digest(target)
        archive=DIST/'BT2_Dat_Quan_NopBai.zip'
        packed=sorted(p for p in staged.rglob('*') if p.is_file())
        with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
            for p in packed:z.write(p,Path(staged.name)/p.relative_to(staged))
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
            for p in packed:
                assert z.read((Path(staged.name)/p.relative_to(staged)).as_posix())==p.read_bytes()
        # Only replace the generated BT2 copy. BT1 additions in the group are preserved.
        dest=GROUP/'BT2_Dat_Quan'
        assert dest.resolve().is_relative_to(DIST.resolve())
        if dest.exists():shutil.rmtree(dest)
        shutil.copytree(staged,dest)
    shutil.copytree(ROOT/'submission/BT1_Danh',GROUP/'BT1_Danh',dirs_exist_ok=True)
    (GROUP/'README_NHOM.md').write_text(
        '# Bài nộp nhóm\n\nBT2: Trịnh Minh Đạt và Nguyễn Hữu Minh Quân. '
        'BT1: Danh bổ sung.\n\n'
        'Trong BT2_Dat_Quan chạy:\n\n'
        '```powershell\npython -m pip install -r requirements.txt\n'
        'python f0_compare.py evaluate\n```\n\n'
        'Slide ở BT2_Dat_Quan/presentation. Kết quả ở BT2_Dat_Quan/results/comparison.\n',
        encoding='utf-8')
    print(f'Group folder: {GROUP}')
    print(f'BT2 ZIP: {archive}')
    print(f'Files in BT2: {len(packed)}')

if __name__=='__main__':build()
