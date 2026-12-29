from parser import parse_markdown


def test_list_items_are_emitted():
    document = parse_markdown('- first\n- second\n')

    assert [block.type for block in document.body] == ['list']
    assert [item.content for item in document.body[0].children] == ['first', 'second']
