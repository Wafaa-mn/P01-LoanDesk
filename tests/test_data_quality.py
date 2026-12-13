
from scripts.data_quality import generate, profile


def test_profile_date():
    row, visual = profile('DueDate', ['2026-10-01', '', 'bad'])
    assert row[1:4] == ['date', 1, 2]
    assert row[-1] == 1
    assert '2026-10' in visual


def test_profile_numeric():
    row, visual = profile('Quantity', ['1', '2', '2', ''])
    assert row[1:4] == ['numeric', 1, 2]
    assert visual


def test_generate(tmp_path):
    from shutil import copytree
    from scripts.data_quality import ROOT

    copytree(ROOT / 'data', tmp_path / 'data')
    output_dir = tmp_path / 'output'
    output_dir.mkdir()

    rejected_csv = (
        "SourceRow,RecordID,ReasonCode\n"
        "3,L-0003,DUPLICATE_ID\n"
    )
    (output_dir / 'rejected_rows.csv').write_text(
        rejected_csv,
        encoding='utf-8',
    )

    result = generate(tmp_path).read_text(encoding='utf-8')
    assert 'Three observations' in result
    assert 'DUPLICATE_ID' in result
    assert 'DueDate distribution' in result
