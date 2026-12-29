import pytest

from layout import LayoutEngine, PageGeometry
from parser import BlockNode, InlineNode
from typography import Typography


def test_list_item_layout_contains_bullet_and_text():
    engine = LayoutEngine(PageGeometry(), Typography())
    item = BlockNode(
        type='list_item',
        content='item',
        inline=[InlineNode(type='text', content='item')],
    )

    paragraph = engine.layout_block(item, engine.geometry.text_width)

    assert len(paragraph.lines) == 1
    assert ''.join(part.text for part in paragraph.lines[0].items) == '• item'


def test_list_item_uses_full_width_after_indent_and_bullet():
    typography = Typography()
    engine = LayoutEngine(PageGeometry(), typography)
    item = BlockNode(
        type='list_item',
        inline=[InlineNode(type='text', content='word word word word word word')],
    )

    paragraph = engine.layout_block(item, 200)

    assert len(paragraph.lines) == 1
    assert paragraph.lines[0].width <= 200 - typography.get_list_indent()


def test_page_fit_accepts_the_exact_bottom_boundary():
    geometry = PageGeometry()
    engine = LayoutEngine(geometry, Typography())

    assert engine.fits_on_page(geometry.text_height)
    assert not engine.fits_on_page(geometry.text_height + 0.01)

    engine.advance(geometry.text_height)
    assert engine.current_y == geometry.margin_bottom
    assert engine.fits_on_page(0)

    engine.reset_page()
    assert engine.current_page == 1
    assert engine.current_y == geometry.height - geometry.margin_top


def test_mixed_inline_layout_retains_text_fonts_and_width_limits():
    typography = Typography()
    engine = LayoutEngine(PageGeometry(), typography)
    nodes = [
        InlineNode('text', 'plain '),
        InlineNode('bold', 'bold '),
        InlineNode('italic', 'italic '),
        InlineNode('bold_italic', 'both '),
        InlineNode('code', 'code'),
    ]
    block = BlockNode(type='paragraph', inline=nodes)

    paragraph = engine.layout_block(block, 65)

    assert len(paragraph.lines) > 1
    assert all(line.width <= 65 for line in paragraph.lines)
    assert ''.join(item.text for line in paragraph.lines for item in line.items) == ''.join(
        node.content for node in nodes
    )
    expected = {
        'plain ': ('Helvetica', 11, False, False, False),
        'bold ': ('Helvetica-Bold', 11, True, False, False),
        'italic ': ('Helvetica-Oblique', 11, False, True, False),
        'both ': ('Helvetica-BoldOblique', 11, True, True, False),
        'code': ('Courier', 9.9, False, False, True),
    }
    items = [
        item
        for line in paragraph.lines
        for item in line.items
        if item.text
    ]
    assert len(items) == len(expected)
    for item in items:
        font_name, font_size, is_bold, is_italic, is_code = expected[item.text]
        assert item.font_name == font_name
        assert item.font_size == pytest.approx(font_size)
        assert (item.is_bold, item.is_italic, item.is_code) == (
            is_bold,
            is_italic,
            is_code,
        )


def test_code_block_layout_preserves_blank_and_indented_lines():
    typography = Typography()
    engine = LayoutEngine(PageGeometry(), typography)
    block = BlockNode(type='code_block', content='first\n\n  indented')

    paragraph = engine.layout_block(block, 200)

    assert [line.items[0].text for line in paragraph.lines] == [
        'first',
        '',
        '  indented',
    ]
    assert all(line.items[0].is_code for line in paragraph.lines)
    assert all(line.items[0].font_name == 'Courier' for line in paragraph.lines)
    assert paragraph.height == 3 * typography.get_line_height(
        typography.get_code_font_size()
    )
    assert paragraph.indent == typography.get_code_indent()


def test_list_item_wraps_every_line_inside_its_indented_width():
    typography = Typography()
    engine = LayoutEngine(PageGeometry(), typography)
    text = 'one two three four five six seven'
    item = BlockNode(
        type='list_item',
        inline=[InlineNode(type='text', content=text)],
    )

    paragraph = engine.layout_block(item, 120)

    assert len(paragraph.lines) > 1
    assert all(
        line.width <= 120 - typography.get_list_indent()
        for line in paragraph.lines
    )
    assert ''.join(
        part.text for line in paragraph.lines for part in line.items
    ) == '• ' + text
