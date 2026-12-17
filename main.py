from ai.question_gen import generate_question
from core.scoreboard import Scoreboard
from ai.tool_loop import run_tool_loop

sb = Scoreboard()
sb.add_player("Ola"); sb.add_player("Marek")

answer = run_tool_loop("Give Ola 30 points", sb)
print(answer)

answer = run_tool_loop("Give Ola -20 points", sb)
print(answer)
print(sb.standings())      # the truth: check this, not the model's words

paragraph = "W 1815 Mickiewicz wyjechał do Wilna w celu podjęcia studiów. Studiował nauki humanistyczne na Cesarskim Uniwersytecie Wileńskim – czołowej uczelni dla ziem Rzeczypospolitej zajętych przez Imperium Rosyjskie. Studia podjął na Wydziale Nauk Fizycznych i Matematycznych, uczęszczając jednocześnie na wykłady Wydziału Nauk Moralnych i Politycznych oraz Literatury i Sztuk Wyzwolonych. Trudna sytuacja materialna rodziny po śmierci ojca skłoniła go do podjęcia nauki w uniwersyteckim Seminarium Nauczycielskim, co gwarantowało później zatrudnienie w szkołach carskich. Studia ukończył w 1819 ze stopniem magistra[27]. Wikipedia"

q = generate_question(paragraph)
if q is None:
    print("Generation failed, skipping")
else:
    print(q.question, q.choices, q.correct_index)