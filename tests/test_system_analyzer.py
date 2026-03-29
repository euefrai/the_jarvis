from pathlib import Path

from modules.system_analyzer import SystemAnalyzer


def test_system_analyzer_generates_report_and_images(tmp_path):
    analyzer = SystemAnalyzer()
    analyzer.report_folder = str(tmp_path)

    report, images = analyzer.analyze_system()

    assert isinstance(report, str)
    assert isinstance(images, list)
    assert len(images) == 3
    assert all(Path(path).exists() for path in images)
