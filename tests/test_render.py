from layout import PageGeometry
from parser import BlockNode, Document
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
