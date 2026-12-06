for (const image of document.querySelectorAll(".car-photo img")) {
  const showFallback = () => {
    image.hidden = true;
    image.nextElementSibling.hidden = false;
  };

  image.addEventListener("error", showFallback);
  if (image.complete && !image.naturalWidth) {
    showFallback();
  }
}
