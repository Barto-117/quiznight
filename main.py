from ai.question_gen import generate_question

paragraph = "W 1815 Mickiewicz wyjechał do Wilna w celu podjęcia studiów. Studiował nauki humanistyczne na Cesarskim Uniwersytecie Wileńskim – czołowej uczelni dla ziem Rzeczypospolitej zajętych przez Imperium Rosyjskie. Studia podjął na Wydziale Nauk Fizycznych i Matematycznych, uczęszczając jednocześnie na wykłady Wydziału Nauk Moralnych i Politycznych oraz Literatury i Sztuk Wyzwolonych. Trudna sytuacja materialna rodziny po śmierci ojca skłoniła go do podjęcia nauki w uniwersyteckim Seminarium Nauczycielskim, co gwarantowało później zatrudnienie w szkołach carskich. Studia ukończył w 1819 ze stopniem magistra[27]. Wikipedia"

q = generate_question(paragraph)
if q is None:
    print("Generation failed, skipping")
else:
    print(q.question, q.choices, q.correct_index)