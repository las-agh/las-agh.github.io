# Laboratorium Analityki Społecznej AGH

Statyczna, dwujęzyczna witryna Wydziału Humanistycznego AGH. Quarto 1.11.9 generuje po jednej przewijanej stronie dla każdego języka.

## Struktura

| Ścieżka | Zawartość |
| --- | --- |
| `index.qmd`, `en/index.qmd` | Treść polska i angielska |
| `_quarto.yml`, `en/_metadata.yml` | Konfiguracja witryny i ustawienia językowe |
| `_includes/` | Logo, spis treści z wyborem języka i przyciski powrotu na górę |
| `assets/css/styles.css` | Paleta, typografia i układ |
| `assets/fonts/`, `assets/images/`, `assets/js/` | Fonty z licencjami OFL, grafiki i skrypt podglądu wyglądu |
| `robots.txt`, `.nojekyll` | Wskazówki dla crawlerów i obsługa przez GitHub Pages |
| `docs/` | Gotowa witryna generowana przez Quarto i udostępniana przez GitHub Pages |

## Treść i wygląd

- Oba pliki QMD mają te same kotwice `#about`, `#team` i `#contact`. Spis treści powstaje z nagłówków `##`. Tytuł i opis w metadanych to pola `title` i `description`. Tytuł służy też jako opis alternatywny logo.
- Tekst na stronie jest zapisany małymi literami. Twarde spacje (U+00A0) łączą polskie jednoliterowe spójniki i przyimki z następnym słowem oraz separator „·” z tekstem przed nim w obu językach.
- Profil w sekcji zespołu to blok `:::: {.profile}` z portretem, danymi kontaktowymi w `::: {.profile-details}` i biogramem w `::: {.profile-bio}`. Portrety znajdują się w `assets/images/members/`. Ścieżki w polskim pliku zaczynają się od `assets/`, a w angielskim od `../assets/`. Opis alternatywny obrazu jest w `fig-alt`.
- Domyślne logo dla obu języków wskazuje `_includes/title-block.html`. Warianty panelu zespołu znajdują się w `assets/images/logo/`. Ścieżka faviconu jest w `website.favicon` w konfiguracji.
- Zmienne na początku arkusza CSS określają fonty, kolory oraz wymiary logo i portretów. Manrope, Quicksand i JetBrains Mono są ładowane z lokalnych plików przez deklaracje `@font-face`. Szerokość treści i marginesu ustala blok `grid` w `_quarto.yml`.

## Podgląd i publikacja

Polecenia w terminalu Positrona, w głównym katalogu repozytorium.

```sh
quarto preview
quarto render
```

`quarto preview` uruchamia lokalny podgląd z odświeżaniem po zapisaniu źródeł. `Ctrl+C` zatrzymuje podgląd. `quarto render` generuje całą witrynę w `docs/`. Pliki w `docs/` i pamięć podręczna w `.quarto/` są zarządzane przez Quarto.

W GitHub wybierz **Settings → Pages → Deploy from a branch**, gałąź `main` i katalog `/docs`. Przed publikacją przejrzyj zmiany w źródłach i w `docs/`, w tym pliki usunięte z wygenerowanej witryny. Publikacja następuje po zapisaniu i wysłaniu zmian na wybraną gałąź. [Instrukcja GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)

Adres podglądu jest dostępny w **Settings → Pages** po publikacji. Plik `robots.txt` prosi wszystkie crawlery o pominięcie witryny, obie strony mają dyrektywę `noindex`, a Quarto pomija mapę witryny i pliki dla LLM. Dyrektywy dla robotów nie kontrolują dostępu do publicznego GitHub Pages. Wyszukiwarka może też pokazać adres odkryty z zewnętrznego linku, jeśli blokada crawlowania uniemożliwi jej odczytanie `noindex`. [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site), [dokumentacja Google](https://developers.google.com/search/docs/crawling-indexing/block-indexing)
