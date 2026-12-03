/* Sahifa yuklanishida miltillashsiz mavzuni qo'llaydi (CSP script-src 'self', #262). */
try {
  var saved = window.localStorage.getItem("mlab-theme");
  if (saved === "dark" || saved === "light") {
    document.documentElement.dataset.theme = saved;
  }
} catch {
  // Yopiq rejimda localStorage bloklangan bo'lsa tizim mavzusi ishlaydi.
}
