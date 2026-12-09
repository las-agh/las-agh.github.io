# Laboratorium Analityki Społecznej AGH

Statyczna, dwujęzyczna witryna Wydziału Humanistycznego AGH. Quarto 1.11.9 generuje po jednej przewijanej stronie dla każdego języka.

## Struktura

| Ścieżka | Zawartość |
| --- | --- |
| `index.qmd`, `en/index.qmd` | Treść polska i angielska |
| `_quarto.yml`, `en/_metadata.yml` | Konfiguracja witryny i ustawienia językowe |
| `_includes/` | Logo, spis treści z wyborem języka i przyciski powrotu na górę |
| `assets/css/styles.css` | Paleta, typografia i układ |
| `assets/fonts/`, `assets/images/` | Fonty z licencjami OFL i grafiki |
| `robots.txt`, `.nojekyll` | Wskazówki dla crawlerów i obsługa przez GitHub Pages |
| `docs/` | Pliki publikacji, mapa witryny i kopie tekstowe generowane przez Quarto |

## Treść i wygląd

- Oba pliki QMD mają te same kotwice `#about`, `#team` i `#contact`. Spis treści powstaje z nagłówków `##`. Tytuł i opis w metadanych to pola `title` i `description`. Tytuł służy też jako opis alternatywny logo.
- Tekst na stronie jest zapisany małymi literami. Twarde spacje (U+00A0) łączą polskie jednoliterowe spójniki i przyimki z następnym słowem oraz separator „·” z tekstem przed nim w obu językach.
- Profil w sekcji zespołu to blok `:::: {.profile}` z portretem i wewnętrznym blokiem `::: {.profile-details}`. Portrety znajdują się w `assets/images/members/`. Ścieżki w polskim pliku zaczynają się od `assets/`, a w angielskim od `../assets/`. Opis alternatywny obrazu jest w `fig-alt`.
- Obie wersje korzystają z `assets/images/logo/logo.svg`. Ścieżka faviconu jest w `website.favicon` w konfiguracji.
- Zmienne na początku arkusza CSS określają fonty, kolory oraz wymiary logo i portretów. Manrope i JetBrains Mono są ładowane z lokalnych plików przez deklaracje `@font-face`. Szerokość treści i marginesu ustala blok `grid` w `_quarto.yml`.

## Podgląd i publikacja

Polecenia w terminalu Positrona, w głównym katalogu repozytorium.

```sh
quarto preview
quarto render
```

`quarto preview` uruchamia lokalny podgląd z odświeżaniem po zapisaniu źródeł. `Ctrl+C` zatrzymuje podgląd. `quarto render` generuje całą witrynę w `docs/`. Pliki w `docs/` i pamięć podręczna w `.quarto/` są zarządzane przez Quarto.

Publikacja odbywa się w GitHub Desktop na gałęzi `main`. Po przejrzeniu zmian w źródłach i w `docs/` kolejność to **Commit to main**, a następnie **Push origin**. GitHub Pages publikuje zawartość `/docs` pod [adresem witryny](https://las-agh.github.io/).
