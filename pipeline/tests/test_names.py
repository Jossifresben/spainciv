import pytest

from spainciv.names import display_name


@pytest.mark.parametrize(
    "ine, shown",
    [
        ("Coruña, A", "A Coruña"),
        ("Rozas de Madrid, Las", "Las Rozas de Madrid"),
        ("Palmas de Gran Canaria, Las", "Las Palmas de Gran Canaria"),
        ("Hospitalet de Llobregat, L'", "L'Hospitalet de Llobregat"),
        ("Eliana, l'", "L'Eliana"),
        ("Escala, L'", "L'Escala"),
        ("Bisbal d'Empordà, La", "La Bisbal d'Empordà"),
        ("Alicante/Alacant", "Alicante/Alacant"),
        ("Madrid", "Madrid"),
        ("Rozas de Puerto Real", "Rozas de Puerto Real"),
        ("Pobla de Segur, La", "La Pobla de Segur"),
        ("Gudiña, A", "A Gudiña"),
        ("Rúa, A", "A Rúa"),
        ("Santa Eulària des Riu", "Santa Eulària des Riu"),
        ("Valle de Yerri/Deierri", "Valle de Yerri/Deierri"),
    ],
)
def test_display_name(ine, shown):
    assert display_name(ine) == shown
