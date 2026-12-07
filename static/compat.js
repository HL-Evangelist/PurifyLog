/* PurifyLog browser compatibility (loaded first, before every other script).
 *
 * Written in old JavaScript (ES5) on purpose, so that it runs in any browser:
 *  1. It adds the few newer functions the interface uses, when the browser lacks them.
 *  2. It checks that the browser understands the JavaScript the interface is written in
 *     (Chrome/Edge 80, Firefox 74, Safari 13.1 or newer: browsers from 2020 on). If not,
 *     it shows a clear message with what to do, instead of an empty page. The syntax test
 *     is syntax-check.js, loaded right after this file: a browser that cannot read it never
 *     sets PURIFYLOG_MODERN_SYNTAX. (new Function cannot be used: the page's security policy
 *     forbids it.)
 * tests/test_compat.py checks that this file stays ES5.
 */
(function () {
  "use strict";

  // ---- small additions (only when missing)
  if (typeof window.structuredClone !== "function") {
    // PurifyLog only copies plain data (from JSON), so a JSON round trip is an exact copy.
    window.structuredClone = function (value) { return value === undefined ? undefined : JSON.parse(JSON.stringify(value)); };
  }
  if (!String.prototype.replaceAll) {
    String.prototype.replaceAll = function (search, replacement) {
      if (search instanceof RegExp) { return this.replace(search, replacement); }
      return this.split(String(search)).join(String(replacement));
    };
  }
  if (!Object.fromEntries) {
    Object.fromEntries = function (entries) {
      var out = {};
      Array.prototype.forEach.call(Array.from(entries), function (pair) { out[pair[0]] = pair[1]; });
      return out;
    };
  }
  if (!Array.prototype.flat) {
    Array.prototype.flat = function (depth) {
      var d = depth === undefined ? 1 : Number(depth);
      return Array.prototype.reduce.call(this, function (acc, v) {
        return acc.concat(Array.isArray(v) && d > 0 ? Array.prototype.flat.call(v, d - 1) : [v]);
      }, []);
    };
  }
  if (!Array.prototype.flatMap) {
    Array.prototype.flatMap = function (fn, thisArg) { return Array.prototype.map.call(this, fn, thisArg).flat(1); };
  }

  // ---- can this browser run the interface?
  function supported() {
    return window.PURIFYLOG_MODERN_SYNTAX === true && typeof window.fetch === "function" && typeof window.Promise === "function" && typeof window.URLSearchParams === "function"
      && typeof Array.from === "function" && typeof Object.assign === "function";
  }

  function showMessage() {
    window.PURIFYLOG_BROWSER_TOO_OLD = true;
    var address = window.location.href.split("#")[0];
    var box = document.createElement("div");
    box.setAttribute("role", "alert");
    box.style.cssText = "max-width:640px;margin:48px auto;padding:24px 28px;font:16px/1.5 Arial,Helvetica,sans-serif;"
      + "color:#1d2b31;background:#fff;border:2px solid #b3261e;border-radius:10px";
    box.innerHTML = "<h1 style='font-size:22px;margin:0 0 10px'>This web browser is too old for PurifyLog</h1>"
      + "<p>PurifyLog runs in a web browser from 2020 or later: <b>Chrome</b>, <b>Microsoft Edge</b> or <b>Firefox</b> (any recent version), "
      + "or <b>Safari 13.1</b> or newer.</p>"
      + "<p><b>What to do:</b> open this address in one of those browsers. PurifyLog keeps running; nothing is lost.</p>"
      + "<p style='font:15px monospace;background:#f3f6f7;padding:8px 10px;border-radius:6px;word-break:break-all'>" + address.replace(/</g, "&lt;") + "</p>"
      + "<p>On an older Mac whose Safari cannot be updated, install Firefox or Chrome: both still support older versions of macOS. "
      + "You can also start PurifyLog with a chosen browser: see START_HERE.txt (option <code>--browser</code>).</p>";
    var show = function () {
      document.body.innerHTML = "";
      document.body.style.background = "#eef2f3";
      document.documentElement.style.background = "#eef2f3";
      document.body.appendChild(box);
    };
    show();
  }

  // After every script on the page has run (syntax-check.js included).
  document.addEventListener("DOMContentLoaded", function () { if (!supported()) { showMessage(); } });
})();
