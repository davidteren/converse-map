import time
from collections import Counter
from types import SimpleNamespace

import pytest

from converse_map import chunk
from conftest import FIXTURES, spans

INVOICE = "app/models/invoice.rb"
HOOKS = "app/models/concerns/billing_hooks.rb"


def load(path):
    return (FIXTURES / "sample_repo" / path).read_text()


def chunks_of(path, text=None):
    return chunk.chunk_file(path, load(path) if text is None else text)


def covered(chunks):
    return [line for c in chunks for line in range(c.start_line, c.end_line + 1)]


def layout(chunks):
    return [(c.kind, c.start_line, c.end_line, c.symbol) for c in chunks]


def test_one_chunk_per_method_with_qualified_names_and_a_class_head():
    chunks = chunks_of(INVOICE)
    assert [c.symbol for c in chunks if c.kind == "method"] == [
        "Billing::Invoice#total",
        "Billing::Invoice.overdue",
        "Billing::Invoice#stamp_total",
        "Billing::Invoice#secret_helper",
        "Billing::Invoice.build_from",
    ]
    heads = [c for c in chunks if c.kind == "class"]
    assert [(h.symbol, h.start_line, h.end_line) for h in heads] == [("Billing::Invoice", 2, 4)]
    assert "belongs_to :seller" in heads[0].text
    assert "before_save :stamp_total" in heads[0].text


def test_a_method_chunk_starts_on_its_leading_comment():
    total = next(c for c in chunks_of(INVOICE) if c.symbol == "Billing::Invoice#total")
    assert (total.start_line, total.end_line) == (6, 9)
    assert total.text.lstrip().startswith("# Sum of the line amounts")


def test_a_statement_after_the_methods_lands_in_a_code_chunk_of_the_class():
    code = [c for c in chunks_of(INVOICE) if c.kind == "code"]
    assert layout(code) == [("code", 27, 27, "Billing::Invoice")]
    assert "scope :paid" in code[0].text


def test_the_class_self_lines_and_a_bare_module_line_are_in_no_chunk():
    chunks = chunks_of(INVOICE)
    lines = load(INVOICE).split("\n")
    assert lines[20].strip() == "class << self"
    assert {1, 21, 25}.isdisjoint(covered(chunks))
    assert not [c for c in chunks if c.kind == "module"]


def test_a_compact_class_name_gives_the_same_qualified_names():
    text = "class Billing::Invoice < ApplicationRecord\n  belongs_to :seller\n\n  def total\n    0\n  end\nend\n"
    assert [c.symbol for c in chunks_of("app/models/compact.rb", text)] == [
        "Billing::Invoice",
        "Billing::Invoice#total",
    ]


def test_methods_inside_blocks_are_not_method_chunks():
    assert layout(chunks_of(HOOKS)) == [("module", 1, 14, "BillingHooks")]


def test_each_block_lands_whole_in_its_own_chunk_when_the_cap_is_small(monkeypatch):
    monkeypatch.setattr(chunk, "MAX_LINES", 5)
    chunks = chunks_of(HOOKS)
    assert layout(chunks) == [
        ("module", 1, 2, "BillingHooks"),
        ("code", 4, 8, "BillingHooks"),
        ("code", 10, 14, "BillingHooks"),
    ]
    assert Counter(covered(chunks))[5] == 1  # the `def helper` line


def test_schema_tables_stay_whole_and_foreign_keys_group(monkeypatch):
    monkeypatch.setattr(chunk, "MAX_LINES", 6)
    assert spans(chunks_of("db/schema.rb")) == [(1, 1), (3, 3), (4, 9), (11, 15), (17, 18)]


def test_route_blocks_stay_whole_and_single_routes_group(monkeypatch):
    monkeypatch.setattr(chunk, "MAX_LINES", 5)
    assert spans(chunks_of("config/routes.rb")) == [(1, 2), (4, 8), (10, 11)]


def test_an_oversized_describe_splits_between_its_it_blocks(monkeypatch):
    monkeypatch.setattr(chunk, "MAX_LINES", 5)
    assert spans(chunks_of("spec/models/invoice_spec.rb")) == [(1, 1), (3, 3), (4, 8), (10, 13), (16, 20)]


def test_a_long_method_splits_into_windows_that_keep_its_symbol(monkeypatch):
    monkeypatch.setattr(chunk, "MAX_LINES", 5)
    body = "".join(f"    step_{n}\n" for n in range(10))
    text = f"class Worker\n  def perform\n{body}  end\nend\n"
    methods = [c for c in chunks_of("app/jobs/worker.rb", text) if c.kind == "method"]
    assert spans(methods) == [(2, 6), (7, 11), (12, 13)]
    assert {c.symbol for c in methods} == {"Worker#perform"}


def test_a_bare_private_line_is_in_no_chunk():
    text = "class A\n  def a\n  end\n\n  private\n\n  def b\n  end\nend\n"
    chunks = chunks_of("lib/a.rb", text)
    assert [c.symbol for c in chunks] == ["A#a", "A#b"]
    assert 5 not in covered(chunks)


def test_a_one_line_class_is_one_chunk():
    chunks = chunks_of("lib/errors.rb", "class PaymentError < StandardError; end\n")
    assert layout(chunks) == [("class", 1, 1, "PaymentError")]


def test_a_file_with_a_syntax_error_still_gives_chunks():
    chunks = chunks_of("lib/broken.rb")
    assert chunks
    assert "half_written" in "\n".join(c.text for c in chunks)


def test_a_comments_only_file_gives_one_code_chunk():
    assert layout(chunks_of("lib/comments_only.rb")) == [("code", 1, 2, None)]


def test_a_parser_exception_falls_back_to_text_windows(monkeypatch):
    class Crashing:
        def parse(self, data):
            raise RuntimeError("parser crashed")

    monkeypatch.setattr(chunk, "_ruby_parser", lambda: Crashing())
    chunks = chunks_of(INVOICE)
    assert chunks
    assert {c.kind for c in chunks} == {"text"}


def test_ruby_is_chosen_by_extension_and_by_name():
    assert chunks_of("Gemfile")[0].kind == "code"
    assert chunks_of("lib/tasks/billing.rake", "task :bill do\n  puts 1\nend\n")[0].kind == "code"


@pytest.mark.parametrize("cap", [None, 5])
@pytest.mark.parametrize("path", [INVOICE, HOOKS, "db/schema.rb", "config/routes.rb", "spec/models/invoice_spec.rb"])
def test_every_non_blank_line_lies_in_exactly_one_chunk(path, cap, monkeypatch):
    if cap:
        monkeypatch.setattr(chunk, "MAX_LINES", cap)
    counts = Counter(covered(chunks_of(path)))
    allowed = {"end", "private", "protected", "public", "class << self", "module Billing"}
    for number, line in enumerate(load(path).split("\n"), 1):
        if not line.strip():
            continue
        if line.strip() in allowed:
            assert counts[number] <= 1, (number, line)
        else:
            assert counts[number] == 1, (number, line)


@pytest.mark.parametrize(
    ("text", "symbol"),
    [
        ("class ChargeCard\n  # Charges once.\n  def call\n    :ok\n  end\nend\n", "ChargeCard#call"),
        ("class A\n  class << self\n    # Builds one.\n    def build\n    end\n  end\nend\n", "A.build"),
    ],
)
def test_a_doc_comment_before_the_first_method_stays_with_it(text, symbol):
    method = next(c for c in chunks_of("lib/x.rb", text) if c.kind == "method")
    assert method.symbol == symbol
    assert method.text.lstrip().startswith("#")


def test_a_doc_comment_at_the_top_of_an_oversized_block_is_kept(monkeypatch):
    monkeypatch.setattr(chunk, "MAX_LINES", 3)
    text = "describe X do\n  # the happy path\n  it 'a' do\n    1\n  end\n  it 'b' do\n    2\n  end\nend\n"
    assert "# the happy path" in "\n".join(c.text for c in chunks_of("spec/x_spec.rb", text))


def test_any_call_around_one_method_keeps_it_a_method_chunk():
    text = "class A\n  memoize def total\n    1\n  end\nend\n"
    assert [c.symbol for c in chunks_of("lib/a.rb", text) if c.kind == "method"] == ["A#total"]


@pytest.mark.parametrize("magic", ["# frozen_string_literal: true", "# -*- coding: utf-8 -*-", "# typed: strict"])
def test_a_magic_comment_belongs_to_no_chunk(magic):
    chunks = chunks_of("lib/a.rb", f"{magic}\n\nclass A\n  def x\n  end\nend\n")
    assert all(magic not in c.text for c in chunks)
    assert [c.symbol for c in chunks] == ["A#x"]


def test_a_file_of_only_a_magic_comment_still_gives_a_chunk():
    assert len(chunks_of("lib/a.rb", "# frozen_string_literal: true\n")) == 1


def test_an_empty_two_line_class_gets_its_own_chunk():
    text = "class PaymentError < StandardError\nend\n\nclass B\n  def x\n  end\nend\n"
    assert layout(chunks_of("lib/errors.rb", text))[0] == ("class", 1, 2, "PaymentError")


def test_an_oversized_statement_with_no_block_becomes_code_windows(monkeypatch):
    monkeypatch.setattr(chunk, "MAX_LINES", 5)
    text = "class A\n  X = [\n" + "    1,\n" * 8 + "  ]\nend\n"
    assert layout(chunks_of("lib/a.rb", text)) == [("code", 2, 6, "A"), ("code", 7, 11, "A")]


def test_a_comment_after_a_blank_line_is_not_the_methods_doc():
    text = "class A\n  # detached\n\n  def x\n  end\nend\n"
    assert layout(chunks_of("lib/a.rb", text)) == [("class", 1, 2, "A"), ("method", 4, 5, "A#x")]


def test_a_comment_after_the_last_statement_is_kept():
    text = "class A\n  def x\n  end\n  # trailing note\nend\n"
    assert layout(chunks_of("lib/a.rb", text)) == [("method", 2, 3, "A#x"), ("code", 4, 4, "A")]


@pytest.mark.parametrize(
    ("text", "symbol"),
    [
        ("module Billing\n  class Invoice\n    def Invoice.build\n    end\n  end\nend\n", "Billing::Invoice.build"),
        ("module Billing\n  class ::Invoice\n    def total\n    end\n  end\nend\n", "Invoice#total"),
        ("class A\n  class << B\n    def hi\n    end\n  end\nend\n", "B.hi"),
    ],
)
def test_qualified_names_follow_ruby(text, symbol):
    assert [c.symbol for c in chunks_of("lib/x.rb", text) if c.kind == "method"] == [symbol]


def test_a_comment_after_end_on_the_same_line_is_in_one_chunk():
    text = "class A\n  def y; end # :nodoc:\n  def z\n  end # def z\nend\n"
    chunks = chunks_of("lib/a.rb", text)
    assert max(Counter(covered(chunks)).values()) == 1
    assert [c.symbol for c in chunks] == ["A#y", "A#z"]


def test_a_magic_comment_after_code_is_kept():
    text = "# frozen_string_literal: true\n\nclass A\n  def x\n  end\nend\n\n# typed: strict\nX = 1\n"
    chunks = chunks_of("lib/a.rb", text)
    assert any("# typed: strict" in c.text for c in chunks)  # only the file header drops it
    assert all("frozen_string_literal" not in c.text for c in chunks)


def test_the_magic_comment_check_stays_fast_on_a_long_line():
    line = b"# coding: a" + b" " * 20_000 + b"x"
    started = time.perf_counter()  # the pattern alone, so machine load cannot fail this test
    assert chunk._MAGIC.match(line) is None
    assert time.perf_counter() - started < 1  # two `\s*` in a row took about 2 s on this line


@pytest.mark.parametrize(
    ("text", "statement"),
    [
        ("class Foo; attr_reader :x\n  def y\n  end\nend\n", "attr_reader :x"),
        ("module Billing; VERSION = 1\n  def self.run\n  end\nend\n", "VERSION = 1"),
        ("class Foo; attr_reader :x; def y\n  end\nend\n", "attr_reader :x"),
        ("class Foo\n  X = 1; def y\n  end\nend\n", "X = 1"),
    ],
)
def test_a_statement_on_the_opening_line_is_in_a_chunk(text, statement):
    chunks = chunks_of("lib/a.rb", text)
    assert any(statement in c.text for c in chunks)
    assert max(Counter(covered(chunks)).values()) == 1  # and no line is in two chunks


def test_a_long_run_of_comment_lines_is_collected_in_linear_time():
    # Stand-in nodes carry only the positions `leading` reads, so no parse or load noise
    # hides the cost. Linear takes well under a second; the old list insert took over 15 s.
    count = 200_000
    lines = ["class A"] + ["  # note"] * count + ["  def x", "  end", "end"]
    comments = [SimpleNamespace(start_point=(row, 2), end_point=(row, 8)) for row in range(1, count + 1)]
    method = SimpleNamespace(start_point=(count + 1, 2), end_point=(count + 2, 5))
    started = time.perf_counter()
    run = chunk._RubyChunker("lib/a.rb", lines).leading(comments, method)
    assert time.perf_counter() - started < 5.0
    assert len(run) == count and run[0] is comments[0]


def test_the_fingerprint_names_the_parser():
    assert "tree-sitter 0.26.0, tree-sitter-ruby 0.23.1" in chunk.fingerprint()


def test_a_detached_comment_stays_out_of_a_later_method():
    text = "class A\n  def a\n  end\n\n  # detached\n\n  # attached\n  def b\n  end\nend\n"
    chunks = chunks_of("lib/a.rb", text)
    method_b = next(c for c in chunks if c.symbol == "A#b")
    assert "# attached" in method_b.text and "# detached" not in method_b.text
    assert any("# detached" in c.text for c in chunks)


@pytest.mark.parametrize(
    ("first_line", "kept"),
    [
        ("# Encoding: convert invoices before upload", True),
        ("# encoding: utf-8", False),
        ("# -*- coding: utf-8 -*-", False),
        ("# frozen_string_literal: true", False),
        ("# typed: strict", False),
    ],
)
def test_only_a_real_magic_comment_leaves_the_file_header(first_line, kept):
    chunks = chunks_of("lib/billing.rb", f"{first_line}\nclass Invoice\n  def x\n  end\nend\n")
    assert any(first_line in c.text for c in chunks) is kept


def test_a_trailing_comment_on_the_opening_line_makes_no_chunk():
    chunks = chunks_of("lib/a.rb", "class Foo < Bar # :nodoc:\n  def y\n  end\nend\n")
    assert [c.symbol for c in chunks] == ["Foo#y"]


def test_a_doc_comment_above_a_one_line_class_head_stays_with_the_class():
    chunks = chunks_of("lib/a.rb", "# Doc\nclass Foo; def y\n  end\nend\n")
    assert [(c.kind, c.symbol, c.text) for c in chunks] == [
        ("class", "Foo", "# Doc"),
        ("method", "Foo#y", "class Foo; def y\n  end"),
    ]


@pytest.mark.parametrize("keyword", ["if", "unless"])
def test_a_method_inside_a_class_level_conditional_is_a_method_chunk(keyword):
    text = f"class Foo\n  def a\n  end\n\n  {keyword} Rails.env.test?\n    def reset!\n      wipe\n    end\n  end\nend\n"
    assert layout(chunks_of("lib/foo.rb", text)) == [
        ("method", 2, 3, "Foo#a"),
        ("code", 5, 5, "Foo"),
        ("method", 6, 8, "Foo#reset!"),
    ]


def test_a_conditional_first_in_the_class_is_not_swallowed_by_the_head():
    text = "class Foo\n  if Rails.env.test?\n    # Wipes the table.\n    def reset!\n    end\n\n    private def wipe\n    end\n  end\nend\n"
    chunks = chunks_of("lib/foo.rb", text)
    assert layout(chunks) == [
        ("code", 2, 2, "Foo"),
        ("method", 3, 5, "Foo#reset!"),
        ("method", 7, 8, "Foo#wipe"),
    ]
    assert chunks[1].text.lstrip().startswith("# Wipes the table.")


def test_a_conditional_of_plain_statements_stays_in_the_class_head():
    text = (
        "class Foo\n  belongs_to :seller\n  if Rails.env.production?\n    validates :total, presence: true\n  end\n"
        "\n  def total\n  end\nend\n"
    )
    assert layout(chunks_of("lib/foo.rb", text)) == [("class", 1, 5, "Foo"), ("method", 7, 8, "Foo#total")]


def test_methods_in_elsif_and_else_branches_are_method_chunks():
    text = (
        "class Foo\n  # Pick a store.\n  if redis?\n    def store\n    end\n  elsif memcache?\n    def store\n    end\n"
        "  else\n    def store\n    end\n  end\nend\n"
    )
    assert layout(chunks_of("lib/foo.rb", text)) == [
        ("code", 2, 3, "Foo"),
        ("method", 4, 5, "Foo#store"),
        ("code", 6, 6, "Foo"),
        ("method", 7, 8, "Foo#store"),
        ("code", 9, 9, "Foo"),
        ("method", 10, 11, "Foo#store"),
    ]


def test_a_method_inside_a_top_level_conditional_is_a_method_chunk():
    text = "if Rails.env.test?\n  def reset!\n  end\nend\n"
    assert layout(chunks_of("lib/reset.rb", text)) == [("code", 1, 1, None), ("method", 2, 3, "reset!")]


@pytest.mark.parametrize(
    "line",
    ["if Rails.env.test?; def reset!; end; end", "def reset!; wipe; end if Rails.env.test?"],
)
def test_a_one_line_or_modifier_conditional_stays_one_statement(line):
    assert layout(chunks_of("lib/foo.rb", f"class Foo\n  {line}\nend\n")) == [("class", 1, 2, "Foo")]
