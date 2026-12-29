from unittest.mock import MagicMock, call

import pytest

from layout import LayoutEngine, PageGeometry
from parser import BlockNode, Document, InlineNode
from render import PDFRenderer
from typography import Typography


def test_render_preserves_existing_temporary_sibling(tmp_path):
    output = tmp_path / 'book.pdf'
    sibling = tmp_path / 'book.pdf.tmp'
    sibling.write_bytes(b'keep this file')
    document = Document(chapters=[BlockNode(type='chapter')])
    renderer = PDFRenderer(PageGeometry(), Typography(), str(output))

    renderer.render_document(document)

    assert output.read_bytes().startswith(b'%PDF')
    assert sibling.read_bytes() == b'keep this file'


def test_render_chapter_draws_each_list_item_at_the_list_indent(tmp_path):
    geometry = PageGeometry()
    typography = Typography()
    items = [
        BlockNode(
            type='list_item',
            inline=[InlineNode(type='text', content=text)],
        )
        for text in ('first', 'second')
    ]
    chapter = BlockNode(
        type='chapter',
        children=[BlockNode(type='list', children=items)],
    )
    renderer = PDFRenderer(geometry, typography, str(tmp_path / 'book.pdf'))
    renderer.canvas = MagicMock()

    renderer.render_chapter(chapter, first_chapter=True)

    drawn = [entry.args for entry in renderer.canvas.drawString.call_args_list]
    assert [entry[2] for entry in drawn] == ['• ', 'first', '• ', 'second', '1']
    bullet_width = typography.measure_text('• ', 'Helvetica', 11)
    for bullet, word in zip(drawn[:-1:2], drawn[1:-1:2]):
        assert bullet[0] == geometry.margin_left + typography.get_list_indent()
        assert word[0] == pytest.approx(bullet[0] + bullet_width)


def test_render_chapter_starts_a_new_page_when_the_next_block_does_not_fit(tmp_path):
    geometry = PageGeometry(
        width=200,
        height=180,
        margin_top=30,
        margin_bottom=30,
        margin_left=30,
        margin_right=30,
    )
    typography = Typography()
    block = BlockNode(type='code_block', content='one\ntwo\nthree')
    probe = LayoutEngine(geometry, typography).layout_block(block, geometry.text_width)
    needed = probe.height + probe.space_before + probe.space_after
    geometry.height = geometry.margin_top + geometry.margin_bottom + needed + 10
    chapter = BlockNode(type='chapter', children=[block, block])
    renderer = PDFRenderer(geometry, typography, str(tmp_path / 'book.pdf'))
    renderer.canvas = MagicMock()

    renderer.render_chapter(chapter, first_chapter=True)

    assert renderer.current_page == 2
    assert renderer.canvas.showPage.call_count == 1
    assert renderer.canvas.drawString.call_args_list[-1].args[2] == '2'


def test_render_chapter_draws_footer_on_every_automatic_page(tmp_path):
    geometry = PageGeometry(
        width=200,
        height=180,
        margin_top=30,
        margin_bottom=30,
        margin_left=30,
        margin_right=30,
    )
    typography = Typography()
    block = BlockNode(type='code_block', content='one\ntwo\nthree')
    probe = LayoutEngine(geometry, typography).layout_block(block, geometry.text_width)
    needed = probe.height + probe.space_before + probe.space_after
    geometry.height = geometry.margin_top + geometry.margin_bottom + needed + 10
    chapter = BlockNode(type='chapter', children=[block, block])
    renderer = PDFRenderer(geometry, typography, str(tmp_path / 'book.pdf'))
    renderer.canvas = MagicMock()

    renderer.render_chapter(chapter, first_chapter=True)

    footers = [
        entry.args[2]
        for entry in renderer.canvas.drawString.call_args_list
        if entry.args[1] == geometry.margin_bottom - 24
    ]
    assert footers == ['1', '2']


def test_render_toc_paginates_entries_and_restores_solid_lines(tmp_path):
    geometry = PageGeometry(
        width=300,
        height=180,
        margin_top=30,
        margin_bottom=30,
        margin_left=30,
        margin_right=30,
    )
    renderer = PDFRenderer(geometry, Typography(), str(tmp_path / 'book.pdf'))
    renderer.canvas = MagicMock()
    renderer.toc_entries = [('One', 1, 2), ('Two', 1, 3), ('Three', 1, 4)]

    assert renderer.render_toc() == 2

    assert renderer.current_page == 2
    assert renderer.canvas.showPage.call_count == 1
    assert renderer.canvas.setDash.call_args_list == [call(1, 3), call()] * 3
    drawn = renderer.canvas.drawString.call_args_list
    by_text = {
        text: next(entry.args for entry in drawn if entry.args[2] == text)
        for text in ('One', 'Two', 'Three')
    }
    assert by_text['One'][1] == pytest.approx(78)
    assert by_text['Two'][1] == pytest.approx(150)
    assert by_text['Three'][1] == pytest.approx(125.5)
    assert drawn[-1].args[2] == '2'


def test_render_document_offsets_toc_entries_to_final_chapter_pages(tmp_path):
    output = tmp_path / 'book.pdf'
    document = Document(chapters=[
        BlockNode(type='chapter', content='One'),
        BlockNode(type='chapter', content='Two'),
    ])
    renderer = PDFRenderer(PageGeometry(), Typography(), str(output))

    assert renderer.render_document(document) == str(output)

    assert renderer.toc_entries == [('One', 1, 2), ('Two', 1, 3)]
    assert renderer.current_page == 3
    assert output.read_bytes().startswith(b'%PDF')
