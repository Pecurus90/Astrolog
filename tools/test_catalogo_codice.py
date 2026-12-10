"""Il catalogo del codice (piano 44.3.2.2), visto rosso.

Il catalogo si legge prima di scrivere codice nuovo: se una voce manca o non dice cosa fa, chi
cerca non la trova e la riscrive. Qui si prova che ogni funzione e costante entra con la sua
descrizione, che una voce senza descrizione ferma il commit, e che una pagina vecchia e' rossa.
"""

import os
import sys
import textwrap
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import catalogo_codice as cc

PY = textwrap.dedent(
    '''\
    """Module."""

    # Geometric altitude of the Sun's centre.
    # [C USNO RST_defs: 6, 12, 18]
    CIVIL_DEG = -6.0
    NAUTICAL_DEG = -12.0  # [C USNO]

    BARE = 3  # [T]
    TOKEN = "x"  # noqa: S105 - the header's name, not the secret
    lower_case = 1

    # Bounds of a star, pixels.
    LOW, HIGH = 1, 9
    OWN = 2  # its own words win over the group's
    SKIPPED = (1,)  # fmt: skip


    def documented(x: int) -> int:
        """Twice x.

        More words that stay out."""
        return 2 * x


    def _bare(y: int) -> int:
        def inner() -> int:
            return 1
        return y + inner()
    '''
)

TS = textwrap.dedent(
    """\
    import { memo } from "react";

    /** Shown when the list is empty. */
    export const VUOTO = "—";
    const SENZA = 3;
    const INDIRIZZO = "https://www.example.org/";
    const IN_CODA = 4; // its own words

    // The width of a bar.
    export function larghezza(n: number): number {
      return n * 2;
    }

    export const Riga = memo(function Riga() {
      return <tr />;
    });

    // Height of a row, pixels.
    const Y = (n: number) => n * 20;

    /**
     * A card.
     * Two lines.
     */
    export function Scheda() {
      return <div />;
    }
    """
)


def _by_name(items):
    return {i.name: i for i in items}


def test_python_functions_and_constants_enter_with_their_description():
    items = _by_name(cc.python_items("backend/astrolog/m.py", PY))
    assert set(items) == {
        *("CIVIL_DEG", "NAUTICAL_DEG", "BARE", "TOKEN", "documented", "_bare"),
        *("LOW", "HIGH", "OWN", "SKIPPED"),
    }
    assert items["LOW"].description == items["HIGH"].description == "Bounds of a star, pixels."
    assert items["SKIPPED"].description == "", "fmt: skip says nothing"
    assert items["documented"].kind == cc.Kind.FUNCTION
    assert items["documented"].description == "Twice x."
    assert items["CIVIL_DEG"].description == "Geometric altitude of the Sun's centre."
    assert items["TOKEN"].description == "", "a noqa's reason excuses the lint, says nothing of it"
    assert "return 2 * x" in items["documented"].body


def test_a_group_comment_describes_only_the_constant_right_under_it():
    """Ereditato, un commento di gruppo dava a una costante parole non sue (una nota sul test di
    mutazione come descrizione di cinque costanti): ognuna porta la sua."""
    items = _by_name(cc.python_items("backend/astrolog/m.py", PY))
    assert items["CIVIL_DEG"].description == "Geometric altitude of the Sun's centre."
    assert items["NAUTICAL_DEG"].description == ""
    assert items["OWN"].description == "its own words win over the group's"


def test_a_source_tag_alone_or_no_docstring_is_no_description():
    """Il tag della fonte dice da dove viene il numero, non cosa e': da solo non descrive."""
    items = _by_name(cc.python_items("backend/astrolog/m.py", PY))
    assert items["BARE"].description == ""
    assert items["_bare"].description == ""


def test_typescript_components_functions_and_constants(tmp_path):
    path = tmp_path / "Pagina.tsx"
    path.write_text(TS, encoding="utf-8")
    items = _by_name(cc.typescript_items([path], root=tmp_path))
    assert items["VUOTO"].kind == cc.Kind.CONSTANT
    assert items["VUOTO"].description == "Shown when the list is empty."
    assert items["SENZA"].description == ""
    assert items["INDIRIZZO"].description == "", "the // of an address is no comment"
    assert items["IN_CODA"].description == "its own words"
    assert items["larghezza"].kind == cc.Kind.FUNCTION
    assert items["larghezza"].description == "The width of a bar."
    assert items["Riga"].kind == cc.Kind.COMPONENT
    assert items["Y"].kind == cc.Kind.FUNCTION, "capitalised but drawing nothing"
    assert items["Scheda"].kind == cc.Kind.COMPONENT
    assert items["Scheda"].description == "A card. Two lines."
    assert "return n * 2" in items["larghezza"].body


def _item(name, description="Does it.", file="backend/astrolog/a.py"):
    return cc.Item(file, name, cc.Kind.FUNCTION, description, "")


def test_the_page_lists_every_item_by_file_without_line_numbers():
    page = cc.page([_item("b"), _item("a", file="frontend/src/X.tsx")])
    assert "## backend/astrolog/a.py\n\n- `b` funzione: Does it.\n" in page
    assert page.index("backend/astrolog/a.py") < page.index("frontend/src/X.tsx")
    assert "Voci: 2" in page


def test_the_check_is_red_on_an_item_without_description(tmp_path, capsys):
    """**La prova che conta.** Una funzione nuova senza descrizione ferma il commit."""
    out = tmp_path / "catalogo.md"
    items = [_item("a"), _item("b", description="")]
    out.write_text(cc.page(items), encoding="utf-8")
    assert cc.main([], items=items, page_path=out) == 1
    assert "senza descrizione: backend/astrolog/a.py b" in capsys.readouterr().out
    assert cc.main(["--scrivi"], items=items, page_path=out) == 1


def test_the_check_is_red_on_a_stale_page_and_green_once_written(tmp_path, capsys):
    out = tmp_path / "catalogo.md"
    items = [_item("a")]
    out.write_text("vecchio\n", encoding="utf-8")
    assert cc.main([], items=items, page_path=out) == 1
    assert "e' vecchio" in capsys.readouterr().out
    assert cc.main(["--scrivi"], items=items, page_path=out) == 0
    assert cc.main([], items=items, page_path=out) == 0
    out.write_bytes(out.read_bytes().replace(b"\n", b"\r\n"))
    assert cc.main([], items=items, page_path=out) == 0


def test_the_real_tree_reads_without_errors():
    items = cc.collect()
    files = {i.file for i in items}
    assert any(f.startswith("backend/astrolog/") for f in files)
    assert any(f.startswith("frontend/src/") for f in files)
    assert not any(f.endswith("schema.d.ts") for f in files)
    assert all(Path(cc.ROOT / f).exists() for f in files)
