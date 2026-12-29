from parser import parse_frontmatter, parse_inline, parse_markdown


def test_list_items_are_emitted():
    document = parse_markdown('- first\n- second\n')

    assert [block.type for block in document.body] == ['list']
    assert [item.content for item in document.body[0].children] == ['first', 'second']


def test_list_does_not_consume_following_heading():
    document = parse_markdown('- item\n# Chapter\n')

    assert [block.type for block in document.body] == ['list', 'heading']
    assert document.body[0].children[0].content == 'item'
    assert document.body[1].content == 'Chapter'


def test_frontmatter_is_parsed_and_removed_from_the_body():
    document = parse_markdown(
        '---\ntitle: A Book\ndraft: false\npages: 3\n---\n# Opening\nText'
    )

    assert document.frontmatter == {'title': 'A Book', 'draft': False, 'pages': 3}
    assert [(block.type, block.content) for block in document.body] == [
        ('heading', 'Opening'),
        ('paragraph', 'Text'),
    ]


def test_invalid_frontmatter_falls_back_without_hiding_the_body():
    text = '---\ntitle: [unterminated\n---\nStill visible'

    frontmatter, remaining = parse_frontmatter(text)
    document = parse_markdown(text)

    assert frontmatter == {}
    assert remaining == 'Still visible'
    assert document.frontmatter == {}
    assert document.body[0].content == 'Still visible'


def test_unterminated_frontmatter_is_left_untouched():
    text = '---\ntitle: A Book\nNo closing delimiter'

    assert parse_frontmatter(text) == ({}, text)


def test_inline_styles_are_parsed_in_source_order():
    nodes = parse_inline('plain **bold** *italic* ***both*** `code` end')

    assert [(node.type, node.content) for node in nodes] == [
        ('text', 'plain '),
        ('bold', 'bold'),
        ('text', ' '),
        ('italic', 'italic'),
        ('text', ' '),
        ('bold_italic', 'both'),
        ('text', ' '),
        ('code', 'code'),
        ('text', ' end'),
    ]


def test_code_quote_and_rule_blocks_retain_their_content():
    document = parse_markdown(
        '```python\ndef f():\n    return 1\n```\n\n'
        '> first line\n> second line\n\n---\n'
    )

    assert [block.type for block in document.body] == [
        'code_block',
        'blockquote',
        'horizontal_rule',
    ]
    assert document.body[0].language == 'python'
    assert document.body[0].content == 'def f():\n    return 1'
    assert document.body[1].content == 'first line second line'
    assert [(node.type, node.content) for node in document.body[1].inline] == [
        ('text', 'first line second line')
    ]


def test_h1_headings_split_chapters_without_losing_preamble_or_subheadings():
    document = parse_markdown(
        'Before\n# One\nfirst\n## Section\ninside\n# Two\nsecond'
    )

    assert [chapter.content for chapter in document.chapters] == ['', 'One', 'Two']
    assert [[(block.type, block.content) for block in chapter.children]
            for chapter in document.chapters] == [
        [('paragraph', 'Before')],
        [('paragraph', 'first'), ('heading', 'Section'), ('paragraph', 'inside')],
        [('paragraph', 'second')],
    ]
    assert [block.type for block in document.body] == [
        'paragraph', 'heading', 'paragraph', 'heading', 'paragraph', 'heading', 'paragraph'
    ]


def test_list_continuations_and_following_paragraph_keep_their_boundaries():
    document = parse_markdown('- first\ncontinued\n- second\n\nafter')

    assert [block.type for block in document.body] == ['list', 'paragraph']
    assert [item.content for item in document.body[0].children] == [
        'first continued',
        'second',
    ]
    assert document.body[1].content == 'after'
