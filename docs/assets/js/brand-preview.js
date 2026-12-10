{
  const panel = document.querySelector("#brand-preview");
  const logo = document.querySelector(".site-logo img");
  const root = document.documentElement;
  const logoRoot = new URL("../images/logo/", document.currentScript.src);
  const language = root.lang === "en" ? "EN" : "PL";
  const acronym = language === "EN" ? "SAL" : "LAS";
  const project = panel.querySelector('[name="logo"]');
  const layout = panel.querySelector('[name="layout"]');
  const lettering = panel.querySelector('[name="lettering"]');
  const heading = panel.querySelector('[name="heading"]');
  const quicksand = heading.querySelector('[value="Quicksand"]');
  const body = panel.querySelector('[name="body"]');
  const normalCopy = new Map();
  let usesNormalCase = false;

  function updateCopy(useNormalCase) {
    if (useNormalCase === usesNormalCase) return;
    usesNormalCase = useNormalCase;

    if (useNormalCase && normalCopy.size === 0) {
      const properNames = [
        "AGH", "ORCID", "Manrope", "Quicksand", "JetBrains Mono",
        "Tomasz", "Masłyk", "Dariusz", "Szklarczyk", "Antonina", "Michalska-Sabal",
        "Krzysztof", "Stawarz",
        ...(language === "EN"
          ? ["Social Analytics Lab", "Faculty of Humanities", "University of Krakow", "Department of Society and Technology Studies", "Poland", "PhD"]
          : ["Laboratorium Analityki Społecznej", "Wydział Humanistyczny", "Wydziału Humanistycznego",
             "Wydziale Humanistycznym", "Katedra Studiów nad Społeczeństwem i Technologią",
             "Katedrze Studiów nad Społeczeństwem i Technologią", "Szkoły Doktorskiej", "Kraków", "Krakowie"]),
      ];
      const normalize = text => text.replace(/\s+/gu, " ").toLocaleLowerCase(root.lang);
      const spelling = new Map(properNames.map(name => [normalize(name), name]));
      const namePattern = properNames.map(name => normalize(name).replaceAll(" ", "\\s+")).join("|");
      const names = new RegExp(`(?<![\\p{L}\\p{N}])(?:${namePattern})(?![\\p{L}\\p{N}])`, "giu");
      const firstLetter = /^(\s*[„“"'(]*)(\p{L})/u;
      const sentenceStart = /((?<!\b(?:hab|prof|m\.in|np|itp|itd))[.!?]\s+[„“"'(]*)(\p{L})/gu;
      const capitalize = (_, prefix, letter) => prefix + letter.toLocaleUpperCase(root.lang);
      const blockSelector = "h1, h2, h3, p, li, dt, dd, legend, label, option, .back-to-top, #quarto-skip-link";
      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      let previousBlock;

      while (walker.nextNode()) {
        const node = walker.currentNode;
        const element = node.parentElement;
        const block = element.closest(blockSelector);
        const original = node.data;
        if (!block || !original.trim() || element.closest('a[href^="mailto:"], code, pre, script, style')) continue;

        let text = original.replace(names, match => {
          const words = spelling.get(normalize(match)).split(" ");
          return match.replace(/\S+/gu, () => words.shift());
        });
        text = text.replace(/\((las|sal)\)/gu, match => match.toUpperCase());
        text = text.replace(sentenceStart, capitalize);
        const startsLine = block !== previousBlock || node.previousSibling?.nodeName === "BR";
        const startsWithTitle = language === "PL" && block.matches(".profile h3") && /^\s*(dr|mgr)\s/u.test(text);
        if (startsLine && !startsWithTitle) text = text.replace(firstLetter, capitalize);
        previousBlock = block;
        if (text !== original) normalCopy.set(node, { original, text });
      }
    }

    for (const [node, { original, text }] of normalCopy) {
      node.data = useNormalCase ? text : original;
    }
  }

  function updatePreview() {
    const allowsQuicksand = project.selectedOptions[0].hasAttribute("data-quicksand");
    quicksand.hidden = quicksand.disabled = !allowsQuicksand;
    if (!allowsQuicksand) heading.value = "Manrope";

    const isUppercase = lettering.value === "upper";
    const letters = isUppercase ? acronym : acronym.toLowerCase();
    const letterCase = isUppercase ? "litery-wielkie" : "litery-male";
    const imageLayout = layout.value === "symbol"
      ? "sam-sygnet"
      : `sygnet-z-nazwa-po-prawej--nazwa-${isUppercase ? "tytulowa" : "mala"}`;
    const design = project.value.slice(3);
    const file = [design, heading.value, `${language}-${letters}`, letterCase, imageLayout].join("--");
    const image = new URL(`${project.value}/${heading.value}/${language}/${file}.svg`, logoRoot);
    if (logo.src !== image.href) logo.src = image.href;

    logo.classList.toggle("logo-symbol", layout.value === "symbol");
    updateCopy(isUppercase);
    root.dataset.previewHeading = heading.value;
    root.dataset.previewBody = body.value;
  }

  panel.addEventListener("change", updatePreview);
  window.addEventListener("pageshow", updatePreview);
  updatePreview();
  panel.hidden = false;
}
