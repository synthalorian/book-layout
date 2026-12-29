import sys

import pytest

import main as cli


def test_main_reports_missing_input_without_creating_output(tmp_path, monkeypatch, capsys):
    source = tmp_path / 'missing.md'
    output = tmp_path / 'book.pdf'
    monkeypatch.setattr(sys, 'argv', [
        'book-layout',
        str(source),
        '--output',
        str(output),
    ])

    with pytest.raises(SystemExit) as exc_info:
        cli.main()

    assert exc_info.value.code == 1
    captured = capsys.readouterr()
    assert captured.out == ''
    assert captured.err == f"Error: Input file '{source}' not found.\n"
    assert not output.exists()


def test_main_forwards_a4_and_custom_typesetting_options(tmp_path, monkeypatch, capsys):
    source = tmp_path / 'book.md'
    output = tmp_path / 'book.pdf'
    source.write_text('---\ntitle: Demo\n---\n# One\nBody', encoding='utf-8')
    captured = {}

    class FakeRenderer:
        def __init__(self, geometry, typography, output_path):
            captured['geometry'] = geometry
            captured['typography'] = typography
            captured['output_path'] = output_path
            self.current_page = 2

        def render_document(self, document):
            captured['document'] = document
            return captured['output_path']

    monkeypatch.setattr(cli, 'PDFRenderer', FakeRenderer)
    monkeypatch.setattr(sys, 'argv', [
        'book-layout',
        str(source),
        '--output',
        str(output),
        '--page-size',
        'a4',
        '--font-size',
        '13.5',
        '--margin',
        '40',
    ])

    cli.main()

    geometry = captured['geometry']
    assert (
        geometry.width,
        geometry.height,
        geometry.margin_top,
        geometry.margin_bottom,
        geometry.margin_left,
        geometry.margin_right,
    ) == (595, 842, 40, 40, 40, 40)
    assert captured['typography'].get_body_font_size() == 13.5
    assert captured['output_path'] == str(output)
    assert captured['document'].frontmatter == {'title': 'Demo'}
    assert [chapter.content for chapter in captured['document'].chapters] == ['One']
    assert capsys.readouterr() == (
        f'Parsed 1 chapter(s)\nPDF generated: {output}\nTotal pages: 2\n',
        '',
    )
