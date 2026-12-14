{
  document.addEventListener("click", (event) => {
    const project = event.target.closest("a[data-project-from]");
    if (project) {
      const url = new URL(project.href);
      url.searchParams.set("from", project.dataset.projectFrom);
      project.href = url.href;
    }
  });

  const destinations = new Map([
    ["pl-home", { path: "/#projects", lang: "pl", home: true }],
    ["pl-projects", { path: "/projekty/", lang: "pl" }],
    ["en-home", { path: "/en/#projects", lang: "en", home: true }],
    ["en-projects", { path: "/en/projects/", lang: "en" }],
  ]);
  const source = new URLSearchParams(window.location.search).get("from");
  const destination = destinations.get(source);

  const back = document.querySelector(".project-back");
  if (destination && back) {
    back.href = destination.path;
    back.hreflang = destination.lang;
    if (destination.home) {
      back.querySelector(".project-back-label").textContent = back.dataset.homeLabel;
    }

    const translation = document.querySelector(".publication-translation");
    if (translation) {
      const url = new URL(translation.href);
      url.searchParams.set("from", source);
      translation.href = url.href;
    }
  }
}
