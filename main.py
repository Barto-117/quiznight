import logging

from ai.question_gen import generate_questions
from core.scoreboard import Scoreboard
from ai.tool_loop import run_tool_loop

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

RUN_TOOL_TEST = False   # set to True to test the tool loop again

PARAGRAPH = (
    """Układ Słoneczny – układ planetarny w Drodze Mlecznej, składający się ze Słońca i powiązanych z nim grawitacyjnie ciał niebieskich: ośmiu planet[b], 454 (wg stanu na październik 2026) księżyców[c][2], pięciu planet karłowatych[d] i miliardów (a być może nawet bilionów)[4] małych ciał, do których zalicza się planetoidy, komety i meteoroidy, a także pył międzyplanetarny.

Zbadane regiony Układu Słonecznego zawierają, licząc od Słońca: cztery planety skaliste (Merkury, Wenus, Ziemia, Mars), pas planetoid składający się z małych skalistych ciał, cztery zewnętrzne gazowe olbrzymy (Jowisz, Saturn, Uran, Neptun) oraz drugi pas składający się z obiektów skalno-lodowych, tak zwany Pas Kuipera. Za Pasem Kuipera znajduje się dysk rozproszony, dużo dalej heliopauza i w końcu hipotetyczny Obłok Oorta. Pięć obiektów zaliczonych do klasy planet karłowatych to: Ceres (największy obiekt w pasie planetoid), Pluton (do 24 sierpnia 2006 roku uznawany za 9. planetę Układu)[5], Haumea, Makemake (drugi co do wielkości obiekt w Pasie Kuipera) i Eris (największy znany obiekt w dysku rozproszonym).

Sześć z ośmiu planet i cztery z planet karłowatych mają naturalne satelity, zwane księżycami. Każda z planet zewnętrznych jest otoczona pierścieniami złożonymi z ziaren lodowych i pyłu kosmicznego. Wszystkie planety, z wyjątkiem Ziemi i Urana (który zawdzięcza nazwę greckiemu bóstwu Uranosowi), noszą imiona bóstw z mitologii rzymskiej.

Szacuje się, że formowanie się i ewolucja Układu Słonecznego rozpoczęły się 4,6 miliarda lat temu, gdy na skutek grawitacyjnego zapadnięcia się części niestabilnego obłoku molekularnego rozpoczął się proces formowania Słońca i innych gwiazd. Układ wciąż podlega ewolucyjnym i chaotycznym zmianom i nie będzie istniał wiecznie w obecnej postaci. Za około 4 miliardy lat rozpocznie się zderzenie Galaktyki Andromedy z Drogą Mleczną, a w ciągu około 5 miliardów lat Słońce wielokrotnie się powiększy, stając się czerwonym olbrzymem, co doprowadzi do zniszczenia planet wewnętrznych, w tym Ziemi. Modele ewolucji gwiazd przewidują, że następnie Słońce odrzuci swoje zewnętrzne warstwy jako mgławicę planetarną i przekształci się w białego karła, którego temperatura i jasność będą stopniowo spadać, aż do przekształcenia w nieświecącego czarnego karła."""
)


def test_tool_loop():
    sb = Scoreboard()
    sb.add_player("Ola")
    sb.add_player("Marek")
    print(run_tool_loop("Give Ola 30 points", sb))
    print(run_tool_loop("Give Ola -20 points", sb))
    print(sb.standings())      # the truth: check this, not the model's words


def test_generation(text, n=5, task="simple"):
    questions = generate_questions(text, n=n, task=task)
    print(f"\nAsked for {n}, got {len(questions)} questions (model task: {task})\n")
    for q in questions:
        print(q.question)
        for i, choice in enumerate(q.choices):
            print(f"  {'ABCD'[i]}) {choice}")
        print(f"  quote: {q.source_quote}\n")
    positions = [q.correct_index for q in questions]
    print("Correct answer positions:", positions)


if RUN_TOOL_TEST:
    test_tool_loop()

test_generation(PARAGRAPH, n=5)