```{=html}
<% const english = templateParams?.english; %>
<% if (items.length) { %>
<!-- Safari/VoiceOver needs the explicit list role because the cards have no list markers. -->
<ul class="list project-list" role="list">
<% for (const item of items) {
  const projectPath = "/" + item.outputHref.replace(/^\//, "").replace(/\/index\.html$/, "/");
%>
  <li <%= metadataAttrs(item) %>>
    <a class="project-link" href="<%= projectPath %>" data-project-from="<%= templateParams.source %>">
      <span class="listing-title"><%- item.title %></span>
      <span class="project-arrow" aria-hidden="true">→</span>
<% if (item.description?.trim()) { %>
      <span class="listing-description"><%- item.description %></span>
<% } %>
<% if (item.date) { %>
      <span class="project-meta">
        <span class="listing-date"><%= english ? "Since:" : "Od:" %>&nbsp;<%- item.date %></span>
      </span>
<% } %>
    </a>
  </li>
<% } %>
</ul>
<% } else { %>
<p class="project-empty"><%= english ? "No projects yet." : "Brak projektów." %></p>
<% } %>
```
