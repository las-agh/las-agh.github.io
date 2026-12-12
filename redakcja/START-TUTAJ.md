# Jak dodać projekt albo aktualność

Otwórz główny folder pobranego repozytorium w Positronie przez **File → Open Folder**. Szablony są w folderze [szablony](szablony/).

Jeśli konfigurujesz komputer po raz pierwszy, zainstaluj [Positron](https://positron.posit.co/), [Quarto](https://quarto.org/docs/get-started/) i [Python 3.9 lub nowszy](https://www.python.org/downloads/). Quarto używa Pythona po renderze do aktualizacji mapy witryny i odnośników językowych.

## 1. Skopiuj folder szablonu

| Co dodajesz | Skopiuj folder | Wklej kopię do |
| --- | --- | --- |
| Projekt po polsku | [projekt-pl](szablony/projekt-pl/) | [projekty](../projekty/) |
| Aktualność po polsku | [aktualnosc-pl](szablony/aktualnosc-pl/) | [aktualnosci](../aktualnosci/) |
| Projekt po angielsku | [project-en](szablony/project-en/) | [en/projects](../en/projects/) |
| Aktualność po angielsku | [news-en](szablony/news-en/) | [en/news](../en/news/) |

W Eksploratorze plików lub Finderze skopiuj cały folder i zmień nazwę kopii na krótką nazwę wpisu. Użyj małych liter bez polskich znaków, a słowa połącz myślnikami. Na przykład nowy projekt może znaleźć się w `projekty/badanie-dojazdow/index.qmd`. Nazwa folderu staje się częścią adresu strony, więc wybierz ją przed pierwszą publikacją.

Każdy wpis trafia na listę w języku, w którym go dodano. Tłumaczenie możesz dodać później, kopiując odpowiedni szablon do folderu drugiego języka.

## 2. Uzupełnij plik

Otwórz `index.qmd` w nowym folderze. Na górze, między liniami z trzema myślnikami, wpisz tytuł, jedno- lub dwuzdaniowy opis oraz datę publikacji w formacie `RRRR-MM-DD`. Krótki opis pojawi się na listach i w metadanych strony. Zostaw `draft: true` na czas pracy.

Jeśli wpis ma tłumaczenie, usuń `#` na początku przykładowego wiersza `translation-url` i wpisz w cudzysłowie ścieżkę do drugiej wersji, z ukośnikiem na końcu. Przykład dla polskiego projektu to `translation-url: "/en/projects/travel-survey/"`. Wystarczy wpisać adres na jednej z dwóch stron. Po pełnym renderze odnośnik pojawi się w obu wersjach, gdy obie są gotowe do publikacji. Jeśli wpis ma jedną wersję językową, zostaw przykładowy wiersz z `#`.

Pod nagłówkami wpisz właściwą treść. Możesz zmienić nazwy nagłówków, a Quarto samo zaktualizuje spis treści. Linia zaczynająca się od `## ` tworzy pozycję w spisie. Zostaw przynajmniej jeden taki nagłówek.

Wzory możesz zapisywać jako `$...$` w wierszu lub `$$...$$` w osobnym bloku. Domyślnie przeglądarka wyświetla je w formacie MathML. Jeśli konkretny wpis wymaga MathJax, dodaj w jego metadanych `html-math-method: mathjax`.

Zdjęcie skopiuj do folderu obok `index.qmd`. Użyj prostej nazwy, np. `zdjecie.jpg`, i dodaj je do tekstu tak:

```markdown
![Opis tego, co widać na zdjęciu](zdjecie.jpg)
```

Odnośnik dodasz zapisem `[Tekst odnośnika](https://adres.pl/)`.

## 3. Sprawdź podgląd

Zapisz plik. W Positronie wybierz **Terminal → New Terminal** i wklej polecenie:

```sh
quarto preview
```

Otwórz adres podany w terminalu. Wybierz na stronie **Projekty** albo **Aktualności** i otwórz swój wpis. Sprawdź tytuł, datę, spis treści, zdjęcia i odnośniki. Zmiany zapisane w pliku pojawią się w podglądzie. Aby go zamknąć, naciśnij `Ctrl+C` w terminalu.

Jeśli dodasz nowy folder w trakcie działania podglądu i wpis się nie pojawi, uruchom `quarto preview` ponownie.

Szkic pojawia się w podglądzie, a pełny render pomija jego treść na publicznych listach i w mapie witryny. Samo repozytorium jest publiczne, więc nie wysyłaj do niego prywatnych notatek ani plików zawierających dane poufne.

## 4. Przekaż wpis do publikacji

1. Po sprawdzeniu wpisu zmień `draft: true` na `draft: false`, zapisz plik i zakończ podgląd.
2. W terminalu w głównym folderze repozytorium uruchom `quarto render`. Strona publiczna powstanie w `docs/`. Pliki w tym folderze generuje Quarto, a poprawki treści wprowadzaj w swoim `index.qmd`.
3. Przekaż właścicielowi repozytorium folder wpisu lub zmiany do przejrzenia. Publikacja następuje po wysłaniu zatwierdzonych źródeł i wygenerowanych plików `docs/` na gałąź obsługiwaną przez GitHub Pages.

Listy aktualizują się automatycznie. Strony główne pokazują po trzy najnowsze opublikowane pozycje, a pełne listy zawierają wszystkie wpisy w danym języku. Quarto może zgłosić ostrzeżenie o pustej liście, jeśli w danej sekcji nie ma jeszcze żadnego wpisu.
