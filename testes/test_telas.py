"""Telas: abre o chat e o painel sem secrets, como o site faria, e confere que não quebram.

Precisa do Streamlit instalado (pip install -r requirements-dev.txt). Sem ele, o teste é pulado.
"""

import pytest

AppTest = pytest.importorskip("streamlit.testing.v1").AppTest


@pytest.mark.parametrize("tela", ["telas/chat.py", "telas/painel.py"])
def test_tela_abre_sem_erro(tela):
    app = AppTest.from_file(tela, default_timeout=30).run()
    assert not app.exception, app.exception
    assert app.error, "sem secrets, a tela deveria mostrar um aviso de configuração"
