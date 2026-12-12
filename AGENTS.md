# Instrukcje dla Codex

- Projekt Quarto Website opiera się na Markdown, prostym YAML, fragmentach HTML i jednym arkuszu CSS.
- Przed edycją obowiązuje sprawdzenie stanu Git i zachowanie istniejących zmian oraz treści. Brakujące informacje mają jawne pola do uzupełnienia.
- `index.qmd` i `en/index.qmd` są odpowiednikami językowymi. Współdzielą identyfikatory sekcji i wymagają poprawnych metadanych oraz wzajemnego odnośnika w spisie treści.
- Publiczna treść jest zapisywana zgodnie z konwencją pisowni danego języka, z wielkimi literami na początku zdań i twardymi spacjami tam, gdzie są potrzebne.
- Zmiany powstają w źródłach. Weryfikacja obejmuje pełne `quarto render` i sprawdzenie wyniku w `docs/`.
- Commity, wysyłanie zmian i publikacja należą do właściciela repozytorium i wymagają jego wyraźnej zgody.
