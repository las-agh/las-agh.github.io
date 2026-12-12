# Laboratorium Analityki Społecznej AGH

Statyczna, dwujęzyczna witryna Wydziału Humanistycznego AGH. Quarto 1.11.9 generuje po jednej przewijanej stronie dla każdego języka.

## Struktura

| Ścieżka | Zawartość |
| --- | --- |
| `index.qmd`, `en/index.qmd` | Treść polska i angielska |
| `_quarto.yml`, `en/_metadata.yml` | Konfiguracja witryny i ustawienia językowe |
| `_includes/` | Logo, spis treści z wyborem języka i przyciski powrotu na górę |
| `assets/css/styles-v2.css` | Paleta, typografia i układ |
| `assets/fonts/`, `assets/images/` | Font Quicksand z licencją OFL i grafiki |
| `robots.txt`, `.nojekyll` | Wskazówki dla crawlerów i obsługa przez GitHub Pages |
| `docs/` | Gotowa witryna generowana przez Quarto i udostępniana przez GitHub Pages |

## Treść i wygląd

- Oba pliki QMD mają te same kotwice `#about`, `#team` i `#contact`. Spis treści powstaje z nagłówków `##`. Tytuł i opis w metadanych to pola `title` i `description`. Tytuł służy też jako opis alternatywny logo.
- Wielkie litery stosujemy zgodnie z pisownią każdego języka. Twarde spacje (U+00A0) łączą polskie jednoliterowe spójniki i przyimki z następnym słowem oraz separator „·” z tekstem przed nim w obu językach.
- Profil w sekcji zespołu to blok `:::: {.profile}` z portretem, danymi kontaktowymi w `::: {.profile-details}` i biogramem w `::: {.profile-bio}`. Portrety znajdują się w `assets/images/members/`. Ścieżki w polskim pliku zaczynają się od `assets/`, a w angielskim od `../assets/`. Opis alternatywny obrazu jest w `fig-alt`.
- `_includes/title-block.html` wybiera polskie lub angielskie logo z `assets/images/logo/`. Oba znaki wykorzystują pieczęć 1 z wielkimi literami i nazwą obok sygnetu. Ikonę karty wskazuje `website.favicon` w konfiguracji.
- Logo zawiera kontury liter Quicksand. Dla nagłówków i pozostałego tekstu przeglądarka ładuje Quicksand z lokalnego pliku przez deklarację `@font-face`. Szerokość treści i marginesu ustala blok `grid` w `_quarto.yml`.
- Numer w nazwie arkusza CSS rozróżnia jego wersje w pamięci podręcznej przeglądarek. Aby udostępnić zmieniony arkusz pod nowym adresem, zwiększ numer w nazwie pliku i w polu `format.html.css` w `_quarto.yml`.

## Podgląd i publikacja

Polecenia w terminalu Positrona, w głównym katalogu repozytorium.

```sh
quarto preview
quarto render
```

`quarto preview` uruchamia lokalny podgląd z odświeżaniem po zapisaniu źródeł. `Ctrl+C` zatrzymuje podgląd. `quarto render` generuje całą witrynę w `docs/`. Pliki w `docs/` i pamięć podręczna w `.quarto/` są zarządzane przez Quarto.

W GitHub wybierz **Settings → Pages → Deploy from a branch**, gałąź `main` i katalog `/docs`. Przed publikacją przejrzyj zmiany w źródłach i w `docs/`, w tym pliki usunięte z wygenerowanej witryny. Publikacja następuje po zapisaniu i wysłaniu zmian na wybraną gałąź. [Instrukcja GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)

Adres podglądu jest dostępny w **Settings → Pages** po publikacji. Plik `robots.txt` prosi wszystkie crawlery o pominięcie witryny, obie strony mają dyrektywę `noindex`, a Quarto pomija mapę witryny i pliki dla LLM. Dyrektywy dla robotów nie kontrolują dostępu do publicznego GitHub Pages. Wyszukiwarka może też pokazać adres odkryty z zewnętrznego linku, jeśli blokada crawlowania uniemożliwi jej odczytanie `noindex`. [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site), [dokumentacja Google](https://developers.google.com/search/docs/crawling-indexing/block-indexing)
