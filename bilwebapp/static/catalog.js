const searchForm = document.querySelector(".catalog-search");
const results = document.querySelector("#catalog-results");
const searchError = document.querySelector("#search-error");
let pendingSearch;

function enablePhotoFallbacks(scope) {
  for (const image of scope.querySelectorAll(".car-photo img")) {
    const showFallback = () => {
      image.hidden = true;
      image.nextElementSibling.hidden = false;
    };

    image.addEventListener("error", showFallback);
    if (image.complete && !image.naturalWidth) {
      showFallback();
    }
  }
}

async function updateResults() {
  pendingSearch?.abort();
  const search = new AbortController();
  pendingSearch = search;
  searchError.textContent = "";

  const url = new URL(searchForm.action);
  url.search = new URLSearchParams(new FormData(searchForm));

  try {
    const response = await fetch(url, { signal: search.signal });
    if (!response.ok) {
      throw new Error("Søgningen mislykkedes");
    }

    const page = new DOMParser().parseFromString(await response.text(), "text/html");
    if (!search.signal.aborted) {
      results.replaceChildren(...page.querySelector("#catalog-results").childNodes);
      enablePhotoFallbacks(results);
    }
  } catch {
    if (!search.signal.aborted) {
      searchError.textContent = "Søgningen kunne ikke gennemføres. Prøv igen.";
    }
  }
}

enablePhotoFallbacks(document);
if (searchForm) {
  searchForm.addEventListener("input", updateResults);
  searchForm.addEventListener("submit", (event) => {
    event.preventDefault();
    updateResults();
  });
}
