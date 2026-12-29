import pytest

from typography import Typography


def test_measure_text_fallback_is_cached(monkeypatch):
    typography = Typography()
    calls = []

    def missing_font(text, font_name, font_size):
        calls.append((text, font_name, font_size))
        raise ValueError('unknown font')

    monkeypatch.setattr('typography.pdfmetrics.stringWidth', missing_font)

    assert typography.measure_text('abcd', 'Missing', 10) == 20
    assert typography.measure_text('abcd', 'Missing', 10) == 20
    assert calls == [('abcd', 'Missing', 10)]


def test_font_style_selection_handles_standard_and_custom_fonts():
    typography = Typography()
    expected = {
        'Helvetica': ('Helvetica-Bold', 'Helvetica-Oblique', 'Helvetica-BoldOblique'),
        'Times-Roman': ('Times-Bold', 'Times-Italic', 'Times-BoldItalic'),
        'Custom': ('Custom-Bold', 'Custom-Italic', 'Custom-BoldItalic'),
    }

    for base_font, styles in expected.items():
        assert (
            typography.get_bold_font(base_font),
            typography.get_italic_font(base_font),
            typography.get_bold_italic_font(base_font),
        ) == styles


def test_hyphenation_round_trip_and_short_word_boundary():
    typography = Typography()
    word = 'extraordinary'

    parts = typography.hyphenate_word(word, 80, 'Helvetica', 11)

    assert len(parts) > 1
    assert all(part.endswith('-') for part in parts[:-1])
    assert not parts[-1].endswith('-')
    assert ''.join(part.removesuffix('-') for part in parts) == word
    assert typography.hyphenate_word('word', 80, 'Helvetica', 11) == ['word']
    assert typography.hyphenate_word('', 80, 'Helvetica', 11) == ['']


def test_drop_cap_handles_empty_text_and_preserves_leading_punctuation():
    typography = Typography()

    assert typography.make_drop_cap('', 'Helvetica', 11) == ('', 0, 0, '')

    char, size, width, remaining = typography.make_drop_cap('“Wide”', 'Helvetica', 11)
    assert char == 'W'
    assert size == 33
    assert width == pytest.approx(typography.measure_text('W', 'Helvetica', 33))
    assert remaining == '“ide”'
