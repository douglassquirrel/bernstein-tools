// Runs podium's page script in a test, against an invented browser: osascript -l JavaScript pagedriver.js GIVEN.json
// GIVEN is {html: a whole page as podium sends it, views: {name: a fragment}, steps: [a line of JavaScript, ...]}; printed is a JSON list with
// what each step gave. osascript and JavaScriptCore are part of macOS, so nothing is installed. Every step is run as a browser runs one event:
// what the script put off with a promise is done when the step ends. Nothing is fetched: a request waits in `sent` until a step answers it.
ObjC.import("Foundation");
ObjC.import("JavaScriptCore");

function browser(html, views) {
  var VOID = {input: 1, meta: 1, br: 1, link: 1, img: 1, hr: 1};
  var sent = [], timers = {}, counted = 0, everywhere = {}, clock = Date.parse("2026-10-18T09:40:05Z");

  function plain(text) {
    return text.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#x27;|&#39;/g, "'").replace(/&amp;/g, "&");
  }

  function Node(tag) { this.tag = tag; this.attrs = {}; this.kids = []; this.parentNode = null; this.heard = {}; this.open = false; this.typed = null; }
  Node.prototype = {
    getAttribute: function (name) { return name in this.attrs ? this.attrs[name] : null; },
    setAttribute: function (name, value) { this.attrs[name] = String(value); },
    appendChild: function (kid) {
      if (kid.parentNode) { kid.parentNode.removeChild(kid); }
      kid.parentNode = this;
      this.kids.push(kid);
      return kid;
    },
    removeChild: function (kid) { this.kids.splice(this.kids.indexOf(kid), 1); kid.parentNode = null; return kid; },
    get firstChild() { return this.kids[0] || null; },
    get className() { return this.attrs["class"] || ""; },
    get dataset() {
      var found = {}, name;
      for (name in this.attrs) { if (name.indexOf("data-") === 0) { found[name.slice(5)] = this.attrs[name]; } }
      return found;
    },
    get textContent() { return this.tag === "#text" ? this.words : this.kids.map(function (kid) { return kid.textContent; }).join(""); },
    set textContent(words) { this.kids = []; if (words) { this.appendChild(text(String(words))); } },
    set innerHTML(made) { this.kids = []; parse(made, this); },
    get value() {
      if (this.typed !== null) { return this.typed; }
      if (this.tag === "select") { return this.querySelector("option").getAttribute("value"); }
      return this.attrs.value || "";
    },
    set value(typed) { this.typed = String(typed); },
    querySelectorAll: function (selector) { var top = this; return under(this).filter(function (node) { return matches(node, selector, top); }); },
    querySelector: function (selector) { return this.querySelectorAll(selector)[0] || null; },
    closest: function (selector) { var node = this; while (node && !matches(node, selector)) { node = node.parentNode; } return node; },
    addEventListener: function (type, hear) { (this.heard[type] = this.heard[type] || []).push(hear); },
    focus: function () { document.activeElement = this; },
    showModal: function () { this.open = true; },
    close: function () { var dialog = this; if (this.open) { this.open = false; Promise.resolve().then(function () { fire(dialog, "close"); }); } }
  };
  ["hidden", "disabled", "checked"].forEach(function (name) {
    Object.defineProperty(Node.prototype, name, {
      get: function () { return name in this.attrs; },
      set: function (on) { if (on) { this.attrs[name] = ""; } else { delete this.attrs[name]; } }
    });
  });

  function text(words) { var made = new Node("#text"); made.words = words; return made; }

  function under(node) {
    return node.kids.reduce(function (all, kid) { return kid.tag === "#text" ? all : all.concat([kid], under(kid)); }, []);
  }

  function one(node, simple) {
    // tag, .class, #id, [name], [name="value"] and :checked, joined
    return simple.match(/\[[^\]]*\]|[.#:]?[\w-]+/g).every(function (part) {
      if (part[0] === ".") { return (" " + node.className + " ").indexOf(" " + part.slice(1) + " ") >= 0; }
      if (part[0] === "#") { return node.attrs.id === part.slice(1); }
      if (part === ":checked") { return node.checked; }
      if (part[0] !== "[") { return node.tag === part; }
      var given = /^\[([\w-]+)(?:="(.*)")?\]$/.exec(part);
      return given[1] in node.attrs && (given[2] === undefined || node.attrs[given[1]] === given[2]);
    });
  }

  function matches(node, selector) {
    return selector.split(/,\s*/).some(function (whole) {
      var parts = whole.trim().split(/\s+(?![^\[]*\])/), at = node.parentNode;
      if (!one(node, parts.pop())) { return false; }
      for (; at && parts.length; at = at.parentNode) { if (one(at, parts[parts.length - 1])) { parts.pop(); } }
      return !parts.length;
    });
  }

  function parse(made, into) {
    var at = into, token, tags = /<!--[\s\S]*?-->|<!\w[^>]*>|<(style|script)\b[^>]*>[\s\S]*?<\/\1>|<\/([\w-]+)\s*>|<([\w-]+)((?:\s+[\w:-]+(?:\s*=\s*(?:"[^"]*"|'[^']*'))?)*)\s*(\/?)>|[^<]+/g;
    while ((token = tags.exec(made))) {
      if (token[2]) {
        while (at !== into && at.tag !== token[2]) { at = at.parentNode; }
        if (at !== into) { at = at.parentNode; }
      } else if (token[3]) {
        var node = at.appendChild(new Node(token[3]));
        token[4].replace(/([\w:-]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'))?/g, function (_all, name, two, single) {
          node.attrs[name] = plain(two || single || "");
        });
        if (!token[5] && !VOID[token[3]]) { at = node; }
      } else if (token[0][0] !== "<") {
        at.appendChild(text(plain(token[0])));
      }
    }
  }

  function fire(target, type, more) {
    var event = {target: target, type: type, defaultPrevented: false, preventDefault: function () { this.defaultPrevented = true; }}, node = target;
    Object.keys(more || {}).forEach(function (name) { event[name] = more[name]; });
    for (; node; node = node.parentNode) { (node.heard[type] || []).forEach(function (hear) { hear(event); }); }
    return event;
  }

  var root = new Node("#document");
  parse(html, root);
  var document = {
    body: root.querySelector("body"), activeElement: null, title: "",
    getElementById: function (id) { return root.querySelector("#" + id); },
    createElement: function (tag) { return new Node(tag); },
    querySelector: function (selector) { return root.querySelector(selector); },
    querySelectorAll: function (selector) { return root.querySelectorAll(selector); },
    addEventListener: function (type, hear) { root.addEventListener(type, hear); }
  };
  everywhere.document = document;
  everywhere.location = {search: "?t=secret"};
  everywhere.screen = {availHeight: 800, availLeft: 0};
  everywhere.CSS = {escape: function (name) { return name; }};
  everywhere.URLSearchParams = function (search) { this.get = function (name) { return (new RegExp("[?&]" + name + "=([^&]*)").exec(search) || [])[1] || null; }; };
  function timer(what, after, every) { counted += 1; timers[counted] = {what: what, at: clock + after, every: every}; return counted; }
  Date.now = function () { return clock; };
  everywhere.setInterval = function (what, every) { return timer(what, every, every); };
  everywhere.setTimeout = function (what, after) { return timer(what, after, null); };
  everywhere.clearInterval = everywhere.clearTimeout = function (id) { delete timers[id]; };
  everywhere.AbortController = function () {
    var signal = {aborted: false, heard: []};
    this.signal = signal;
    this.abort = function () { if (!signal.aborted) { signal.aborted = true; signal.heard.forEach(function (hear) { hear(); }); } };
  };
  everywhere.fetch = function (path, asked) {
    return new Promise(function (good, bad) {
      var request = {path: path, body: asked.body ? JSON.parse(asked.body) : null, good: good, bad: bad, open: true};
      sent.push(request);
      if (asked.signal) { asked.signal.heard.push(function () { request.open = false; bad(new Error("The operation was aborted")); }); }
    });
  };

  // --- what the steps say ---
  function waiting(path) {
    var found = sent.filter(function (each) { return each.open && each.path.indexOf(path) === 0; })[0];
    if (!found) { throw new Error("no request to " + path + " waits for an answer"); }
    found.open = false;
    return found;
  }
  function shown(node) {
    for (var at = node; at; at = at.parentNode) { if (at.hidden || (at.tag === "dialog" && !at.open)) { return false; } }
    return true;
  }
  everywhere.sent = function (path) {             // the bodies of what was sent there, without the token
    return sent.filter(function (each) { return each.path === path; }).map(function (each) { return each.body.action; });
  };
  everywhere.press = function (selector) {        // as he can press it: shown, not disabled, and not behind the open dialog
    var node = root.querySelectorAll(selector).filter(shown)[0], dialog = root.querySelector("dialog");
    if (!node) { throw new Error(selector + " is not on the screen"); }
    if (node.disabled) { return "disabled"; }
    if (dialog.open && !node.closest("dialog")) { throw new Error(selector + " is behind the dialog"); }
    fire(node, "click");
    return "pressed";
  };
  everywhere.escape = function (forced) {         // forced: a browser closes a dialog at a second Escape whatever its page says
    var dialog = root.querySelector("dialog");
    fire(document.body, "keydown", {key: "Escape"});
    if (dialog.open && (!fire(dialog, "cancel").defaultPrevented || forced)) { dialog.close(); }
    return dialog.open;
  };
  everywhere.answer = function (path, status, said) {
    var body = typeof said === "string" ? said : JSON.stringify(said);
    waiting(path).good({ok: status >= 200 && status < 300, status: status, text: function () { return Promise.resolve(body); }});
  };
  everywhere.unanswered = function (path) { waiting(path).bad(new Error("Load failed")); };
  everywhere.cut = function (path) {              // the answer began, and its text never came
    waiting(path).good({ok: true, status: 200, text: function () { return Promise.reject(new Error("The network connection was lost")); }});
  };
  everywhere.view = function (name) { everywhere.answer("/view", 200, views[name]); };
  everywhere.words = function (selector) {        // the words of the first such thing that is on the screen, or null
    var node = root.querySelectorAll(selector).filter(shown)[0];
    return node ? node.textContent.replace(/\s+/g, " ").trim() : null;
  };
  everywhere.asked = function (path) {            // [how many requests went there, how many of them still wait]
    var there = sent.filter(function (each) { return each.path.indexOf(path) === 0; });
    return [there.length, there.filter(function (each) { return each.open; }).length];
  };
  everywhere.tick = function () { Object.keys(timers).forEach(function (id) { if (timers[id] && timers[id].every) { timers[id].what(); } }); };
  everywhere.pass = function (seconds) {          // so much time goes by, and each timer that is due by then fires once
    clock += seconds * 1000;
    Object.keys(timers).forEach(function (id) {
      var due = timers[id];
      if (!due || due.at > clock) { return; }
      if (due.every) { while (due.at <= clock) { due.at += due.every; } } else { delete timers[id]; }
      due.what();
    });
  };
  return everywhere;
}

function run(argv) {
  var given = JSON.parse(ObjC.unwrap($.NSString.stringWithContentsOfFileEncodingError(argv[0], $.NSUTF8StringEncoding, null)));
  var page = $.JSContext.alloc.init;

  function evaluated(source) {                    // what it gives, as text; a fault in it ends the run with its words
    page.setObjectForKeyedSubscript($(source), $("source"));
    var said = ObjC.unwrap(page.evaluateScript("try { String((0, eval)(source)); } catch (wrong) { 'WRONG' + wrong; }").toObject);
    if (said.indexOf("WRONG") === 0) { throw new Error(said.slice(5) + " in: " + source.slice(0, 200)); }
    return said;
  }
  evaluated("var made = (" + browser + ")(" + JSON.stringify(given.html) + ", " + JSON.stringify(given.views || {}) + ");"
            + "Object.keys(made).forEach(function (name) { this[name] = made[name]; }, this); var window = this;");
  evaluated(/<script>([\s\S]*)<\/script>/.exec(given.html)[1]);
  return JSON.stringify(given.steps.map(function (step) {
    return JSON.parse(evaluated("JSON.stringify([" + step + "])"))[0];
  }));
}
