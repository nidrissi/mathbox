"""Shared synthetic manuscript for the offline Scout workflows."""

import pytest


@pytest.fixture
def paper(tmp_path):
    main = tmp_path / "paper.tex"
    main.write_text("\\begin{document}\n\\input{setup}\n\\input{claim}\n\\end{document}\n")
    (tmp_path / "setup.tex").write_text(
        "\\section{Setup}\n\\subsection{Domain}\nThe integer n is positive.\n"
    )
    (tmp_path / "claim.tex").write_text(
        "\\section{Application}\nBy the cited theorem, the sequence converges.\n"
    )
    return main
