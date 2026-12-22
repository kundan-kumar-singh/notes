/* Newer Mermaid 11 releases prefix marker ids ("abc-arrowhead"), so the theme's
   "#arrowhead" rules no longer match and arrowheads stay dark in dark mode.
   The label of an "else" section has the same problem. Add matching rules when the theme initialises Mermaid. */
(function () {
  var line = "var(--md-mermaid-sequence-message-line-color)";
  var edge = "var(--md-mermaid-edge-color)";
  var css =
    'marker[id$="-arrowhead"] path,marker[id$="-filled-head"] path{fill:' + line + "!important}" +
    'marker[id$="-crosshead"] path{fill:none!important;stroke:' + line + "!important}" +
    ".sectionTitle,.sectionTitle>tspan{fill:var(--md-mermaid-sequence-label-fg-color)!important;font-family:var(--md-mermaid-font-family)!important}" +
    "marker.composition path,marker.dependency path{fill:" + edge + "!important;stroke:" + edge + "!important}" +
    'marker[id*="barbEnd"] path{fill:' + edge + "!important;stroke:" + edge + "!important}";
  var lib;
  Object.defineProperty(window, "mermaid", {
    configurable: true,
    get: function () { return lib; },
    set: function (value) {
      if (value && value.initialize && !value.arrowsFixed) {
        var original = value.initialize;
        var fixed = Object.create(value);
        fixed.arrowsFixed = true;
        fixed.initialize = function (config) {
          config = Object.assign({}, config);
          config.themeCSS = (config.themeCSS || "") + css;
          return original.call(value, config);
        };
        value = fixed;
      }
      lib = value;
    }
  });
})();
