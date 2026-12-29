from parser import parse_markdown


def test_list_items_are_emitted():
    document = parse_markdown('- first\n- second\n')

    assert [block.type for block in document.body] == ['list']
    assert [item.content for item in document.body[0].children] == ['first', 'second']


def test_list_does_not_consume_following_heading():
    document = parse_markdown('- item\n# Chapter\n')

    assert [block.type for block in document.body] == ['list', 'heading']
    assert document.body[0].children[0].content == 'item'
    assert document.body[1].content == 'Chapter'
