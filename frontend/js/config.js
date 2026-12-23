(function () {
  const params = new URLSearchParams(window.location.search);
  const fromQuery = params.get("api");
  const fromWindow = window.CANOPYWATCH_API;
  const sameOrigin = window.location.origin && window.location.protocol.startsWith("http");
  window.CANOPYWATCH = {
    apiBase: (fromQuery || fromWindow || (sameOrigin ? "" : "http://127.0.0.1:8000")).replace(/\/$/, ""),
  };
})();
