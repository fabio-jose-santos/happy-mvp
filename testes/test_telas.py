"""Telas: abre o site, o chat e o painel sem secrets, como o Streamlit faria, e confere que não quebram.

Precisa do Streamlit instalado (pip install -r requirements-dev.txt). Sem ele, o teste é pulado.
"""

from pathlib import Path

import pytest

AppTest = pytest.importorskip("streamlit.testing.v1").AppTest
RAIZ = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("arquivo", ["app.py", "telas/chat.py", "telas/painel.py"])
def test_tela_abre_sem_erro(arquivo):
    app = AppTest.from_file(str(RAIZ / arquivo), default_timeout=30).run()
    assert not app.exception, app.exception
    assert app.error, "sem secrets, a tela deveria mostrar um aviso de configuração"
