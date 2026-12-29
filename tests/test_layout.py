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
