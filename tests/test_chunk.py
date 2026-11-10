import time

from conftest import FIXTURES, spans

from converse_map import chunk

GUIDE = (FIXTURES / "sample_repo/docs/guide.md").read_text()


def test_a_markdown_file_gives_one_chunk_per_section_with_its_heading_path():
    chunks = chunk.chunk_file("docs/guide.md", GUIDE)
    assert [c.heading for c in chunks] == ["Guide", "Guide > Setup", "Guide > Setup > Install", "Guide > Usage"]
    assert all(c.kind == "section" for c in chunks)
    assert spans(chunks) == [(1, 4), (5, 8), (9, 12), (13, 15)]


def test_a_heading_inside_a_fence_stays_in_its_section():
    text = "# Top\n\n```ruby\n# not a heading\n```\n\n~~~\n# also not\n~~~\n\n## Next\nbody\n"
    chunks = chunk.chunk_file("a.md", text)
    assert [c.heading for c in chunks] == ["Top", "Top > Next"]
    assert "# not a heading" in chunks[0].text
    assert "# also not" in chunks[0].text


def test_an_unclosed_fence_runs_to_the_end_without_an_error():
    text = "# Top\n```\n# inside\nmore\n"
    chunks = chunk.chunk_file("a.md", text)
    assert spans(chunks) == [(1, 4)]


def test_front_matter_lands_in_the_preamble_with_an_empty_heading():
    text = "---\ntitle: Guide\n---\n\n# Guide\nbody\n"
    chunks = chunk.chunk_file("a.md", text)
    assert chunks[0].heading == ""
    assert chunks[0].text.startswith("---\ntitle: Guide")
    assert chunks[1].heading == "Guide"


def test_a_setext_heading_stays_inside_the_section_above():
    text = "# Top\nintro\n\nTitle\n=====\n\nmore\n"
    chunks = chunk.chunk_file("a.md", text)
    assert len(chunks) == 1
    assert "Title\n=====" in chunks[0].text


def test_a_section_over_the_cap_splits_into_contiguous_chunks_with_the_same_heading(monkeypatch):
    monkeypatch.setattr(chunk, "MAX_LINES", 5)
    text = "# Big\n" + "".join(f"line {n}\n" for n in range(2, 13))
    chunks = chunk.chunk_file("a.md", text)
    assert spans(chunks) == [(1, 5), (6, 10), (11, 12)]
    assert {c.heading for c in chunks} == {"Big"}


def test_an_h1_then_an_h3_joins_the_path():
    chunks = chunk.chunk_file("a.md", "# Title\n### Deep\nbody\n")
    assert chunks[-1].heading == "Title > Deep"


def test_a_hashtag_and_seven_hashes_are_not_headings():
    chunks = chunk.chunk_file("a.md", "# Top\n#hashtag\n####### seven\n")
    assert len(chunks) == 1


def test_closing_hashes_are_dropped_but_a_trailing_hash_in_a_word_is_kept():
    chunks = chunk.chunk_file("a.md", "## Setup ##\n\n## C#\n")
    assert [c.heading for c in chunks] == ["Setup", "C#"]


def test_other_files_split_into_line_windows():
    text = "".join(f"<p>{n}</p>\n" for n in range(1, 131))
    chunks = chunk.chunk_file("app/views/invoices/index.html.erb", text)
    assert spans(chunks) == [(1, 60), (61, 120), (121, 130)]
    assert all(c.kind == "text" and c.symbol is None for c in chunks)


def test_a_window_also_stops_at_the_character_cap(monkeypatch):
    monkeypatch.setattr(chunk, "MAX_CHARS", 25)
    chunks = chunk.chunk_file("notes.txt", "aaaaaaaaaa\nbbbbbbbbbb\ncccccccccc\n")
    assert spans(chunks) == [(1, 2), (3, 3)]


def test_an_empty_or_blank_file_gives_no_chunks():
    assert chunk.chunk_file("empty.txt", "") == []
    assert chunk.chunk_file("blank.md", "\n\n  \n") == []


def test_crlf_line_endings_keep_line_numbers():
    chunks = chunk.chunk_file("a.md", "# One\r\nbody\r\n# Two\r\nmore\r\n")
    assert spans(chunks) == [(1, 2), (3, 4)]
    assert chunks[0].text == "# One\nbody"


def test_form_feeds_do_not_split_lines():
    chunks = chunk.chunk_file("notes.txt", "page one\x0cstill line one\nline two\n")
    assert spans(chunks) == [(1, 2)]


def test_chunk_text_equals_the_file_lines_and_the_situated_text_names_path_and_section():
    lines = chunk.split_lines(GUIDE)
    for c in chunk.chunk_file("docs/guide.md", GUIDE):
        assert c.text == "\n".join(lines[c.start_line - 1 : c.end_line])
    install = chunk.chunk_file("docs/guide.md", GUIDE)[2]
    assert chunk.situated_text(install).startswith(
        "path: docs/guide.md\nsection: Guide > Setup > Install\n\n### Install"
    )


def test_a_heading_with_a_long_run_of_spaces_chunks_fast():
    started = time.perf_counter()
    chunks = chunk.chunk_file("docs/x.md", "# a" + " " * 50_000 + "b ##\nbody\n")
    assert time.perf_counter() - started < 1.0  # the old pattern took minutes here
    assert chunks[0].heading == "a" + " " * 50_000 + "b"


def test_split_lines_counts_a_last_line_with_no_newline_and_drops_carriage_returns():
    assert chunk.split_lines("a\nb") == ["a", "b"]
    assert chunk.split_lines("a\r\nb\r\n") == ["a", "b"]


def test_a_window_of_only_blank_lines_is_dropped():
    assert spans(chunk.chunk_file("notes.txt", "a\n" + "\n" * 120 + "b\n")) == [(1, 60), (121, 122)]


def test_the_situated_text_of_a_method_names_its_symbol():
    method = next(c for c in chunk.chunk_file("app/models/invoice.rb", (FIXTURES / "sample_repo/app/models/invoice.rb").read_text()) if c.kind == "method")
    assert chunk.situated_text(method).startswith("path: app/models/invoice.rb\nsymbol: Billing::Invoice#total\n\n")


def test_file_types_ignore_letter_case():
    assert chunk.chunk_file("README.MD", "# A\nbody\n")[0].kind == "section"
    assert chunk.chunk_file("lib/Invoice.RB", "class Invoice\n  def x\n  end\nend\n")[0].symbol == "Invoice#x"


def test_a_byte_order_mark_does_not_hide_the_first_heading():
    assert chunk.chunk_file("docs/a.md", "\ufeff# Title\nbody\n")[0].heading == "Title"


def test_the_keyword_text_spells_the_header_names_as_words():
    code = chunk.Chunk("app/models/invoice.rb", 3, 5, "method", "Billing::InvoiceTotal#compute_total", None, "def compute_total\n  1\nend")
    words = chunk.keyword_text(code).splitlines()[2]
    assert words.startswith("words: ")
    assert {"billing", "invoice", "total", "compute", "method"} <= set(words.removeprefix("words: ").split())


def test_the_embedding_text_is_the_header_and_the_lines_with_no_words_line_or_prefix():
    code = chunk.Chunk("app/models/invoice.rb", 3, 5, "method", "Invoice#total", None, "def total\n  1\nend")
    assert chunk.situated_text(code) == "path: app/models/invoice.rb\nsymbol: Invoice#total\n\ndef total\n  1\nend"
    assert code.text == "def total\n  1\nend"  # the stored snippet source has no header


def test_the_keyword_text_splits_an_acronym_from_the_next_word_and_drops_the_extension():
    code = chunk.Chunk("lib/a.rb", 1, 2, "method", "Net::HTTPClient#parse_response", None, "def parse_response\nend")
    words = chunk.keyword_text(code).splitlines()[2].removeprefix("words: ").split()
    assert {"net", "http", "client", "parse", "response"} <= set(words)
    assert "httpclient" not in words and "rb" not in words
