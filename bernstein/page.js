(function () {
  var token = new URLSearchParams(location.search).get("t") || "";
  var lost = document.getElementById("lost");
  var dialog = document.getElementById("act");
  var title = document.getElementById("act-title");
  var options = document.getElementById("act-options");
  var shown = document.getElementById("act-shown");
  var command = document.getElementById("act-command");
  var output = document.getElementById("act-output");
  var note = document.getElementById("act-note");
  var waits = document.getElementById("act-waits");
  var progress = document.getElementById("act-progress");
  var progressText = document.getElementById("act-progress-text");
  var ticking = null;    // the timer that counts the seconds while conduct runs
  var problem = document.getElementById("act-problem");
  var cancel = document.getElementById("act-cancel");
  var go = document.getElementById("act-go");
  var names = {start: "Start", stop: "Stop", dormant: "Dormant", wake: "Wake", dream: "Dream"};
  var asked = null;      // {verb, project} or {verb, all: true}: what the open dialog is about
  var step = "options";  // options, then done
  var asking = null;     // {verb, project}: the strip's question that is open. Kept by project, since every refresh makes the entries again
  var focusKey = null;   // which button had the focus before a refresh, put back after it
  var stripnote = document.getElementById("stripnote");

  function say(text) {
    if (stripnote) { stripnote.textContent = text; stripnote.hidden = !text; }
  }

  function focusOf() {
    var on = document.activeElement;
    var button = on && on.closest ? on.closest("button.sact, button.askgo, button.askno") : null;
    var holder = button ? button.closest("[data-project]") : null;
    return holder ? {cls: button.className, verb: holder.dataset.verb || "", project: holder.dataset.project} : null;
  }

  function reask() {
    // shows the open question again after the entries were made again, wherever its entry now is; drops it if the entry has gone
    if (asking) {
      var found = document.querySelector('.ask[data-project="' + CSS.escape(asking.project) + '"][data-verb="' + asking.verb + '"]');
      if (!found) {
        say(asking.project + ": its session has gone: nothing was sent.");
        asking = null;
      } else {
        found.hidden = false;
        if (asking.problem) { add(found, "p", asking.problem, {"class": "askproblem", role: "alert"}); }
        if (asking.unknown) { found.querySelector("button.askgo").hidden = true; }      // it may be under way: not to be sent again from here
      }
    }
    if (focusKey) {
      Array.prototype.forEach.call(document.querySelectorAll("#view button.sact, #view button.askgo, #view button.askno"), function (button) {
        var holder = button.closest("[data-project]");
        if (holder && button.className === focusKey.cls && holder.dataset.project === focusKey.project &&
            (holder.dataset.verb || "") === focusKey.verb) { button.focus(); }
      });
      focusKey = null;
    }
  }

  function closeAsk() {
    Array.prototype.forEach.call(document.querySelectorAll("#view .ask"), function (made) { made.hidden = true; });
    asking = null;
  }

  var looking = null;            // what can give up the refresh under way; null when there is none
  var fresh = Date.now();        // when what is shown came
  var unanswered = null;         // since when podium has been asked with no answer; null when the last was answered

  function old(why) {
    lost.textContent = "podium is not answering (" + why + "). What is shown here is from " + new Date(fresh).toISOString().slice(11, 16) +
                       "Z. Is its Terminal command still running?";
    lost.hidden = false;
  }

  function refresh() {
    // one at a time: a refresh he asks for himself takes the place of the one under way, whose picture is from before what he did
    var named = document.body.dataset.page, mine = new AbortController(), late = false;
    var limit = setTimeout(function () { late = true; mine.abort(); }, 30000);
    if (looking) { looking.abort(); }
    looking = mine;
    if (unanswered === null) { unanswered = Date.now(); }
    focusKey = focusOf();
    return fetch("/view?t=" + encodeURIComponent(token) + (named ? "&page=" + encodeURIComponent(named) : "") + (document.body.dataset.strip ? "&strip=1" : ""), {cache: "no-store", signal: mine.signal}).then(function (answer) {
      if (!answer.ok) { throw new Error("it answered " + answer.status); }
      return answer.text();
    }).then(function (made) {
      if (looking !== mine) { return; }
      fresh = Date.now();
      unanswered = null;
      document.getElementById("view").innerHTML = made;
      var slot = document.getElementById("fuelslot");        // the strip's Fuel block is first on the page, above podium's own lines
      if (slot) {
        while (slot.firstChild) { slot.removeChild(slot.firstChild); }
        var end = document.querySelector("#view [data-fuel-end]");
        while (end && end.parentNode.firstChild !== end) { slot.appendChild(end.parentNode.firstChild); }
        if (end) { end.parentNode.removeChild(end); }
      }
      reask();
      var marker = document.getElementById("needs");
      var needing = marker ? parseInt(marker.getAttribute("data-needs"), 10) : 0;
      var asof = marker ? marker.getAttribute("data-asof") : null;          // an old picture says so in the tab too
      document.title = (needing > 0 ? "(" + needing + ") " : "") + "podium" + (asof ? ", as of " + asof : "");
      lost.hidden = true;
    }).catch(function (why) {
      if (looking === mine) { old(late ? "no answer in 30 seconds" : why.message); }
    }).then(function () {
      clearTimeout(limit);
      if (looking === mine) { looking = null; }
    });
  }

  function post(path, body) {
    // {ok, said, unknown}: unknown where no answer came, or one that does not say whether anything was run. It is never said that nothing was
    var look = "It may be under way: look in Activity before you send it again.";
    body.t = token;
    return fetch(path, {method: "POST", cache: "no-store", headers: {"Content-Type": "application/json"},
                        body: JSON.stringify(body)}).then(function (answer) {
      return answer.text().then(function (text) {
        var said;
        try { said = JSON.parse(text); } catch (notJson) { said = {error: text.trim() || "podium answered " + answer.status}; }
        if (answer.status >= 500) { said.error = (said.error || "podium answered " + answer.status) + " " + look; }
        return {ok: answer.ok, said: said, unknown: answer.status >= 500};
      });
    }).catch(function (why) {
      return {ok: false, said: {error: "No answer came (" + why.message + "). " + look}, unknown: true};
    });
  }

  function add(parent, tag, text, attributes) {
    var made = document.createElement(tag);
    if (text) { made.textContent = text; }
    Object.keys(attributes || {}).forEach(function (name) { made.setAttribute(name, attributes[name]); });
    parent.appendChild(made);
    return made;
  }

  function field(labelText, id) {
    var holder = add(options, "div", "", {"class": "field"});
    add(holder, "label", labelText, {"for": id});
    return holder;
  }

  function choice(parent, name, value, text, checked) {
    var line = add(parent, "label", "", {"class": "choice"});
    var radio = add(line, "input", "", {type: "radio", name: name, value: value});
    radio.checked = checked;
    add(line, "span", text);
    return radio;
  }

  function minutesField(labelText) {
    return add(field(labelText, "act-minutes"), "input", "",
               {type: "number", id: "act-minutes", min: "5", max: "240", value: "60"});
  }

  function build(verb) {
    options.textContent = "";
    if (verb === "start") {
      add(field("A brief for the session (optional). It is sent word for word.", "act-brief"), "textarea", "",
          {id: "act-brief"});
      add(field("A name for the session in the app's list (optional; else the project and the day)", "act-name"),
          "input", "", {type: "text", id: "act-name", maxlength: "60"});
      var pace = add(field("Mail pace", "act-pace"), "select", "", {id: "act-pace"});
      add(pace, "option", "Leave as it is", {value: ""});
      ["eager", "normal", "relaxed"].forEach(function (level) { add(pace, "option", level, {value: level}); });
    } else if (verb === "stop") {
      var first = add(options, "fieldset", "");
      add(first, "legend", "Dream first?");
      choice(first, "act-dream", "no", "No: hand over and stop now", true);
      choice(first, "act-dream", "yes", "Yes: dream first, then hand over and stop", false);
      minutesField("Minutes to dream, if dreaming first (5 to 240)");
      add(field("Seconds to wait for the handover, if stopping now (optional, 1 to 600)", "act-wait"), "input", "",
          {type: "number", id: "act-wait", min: "1", max: "600"});
    } else if (verb === "dream") {
      minutesField("Minutes to dream (5 to 240)");
      var then = add(field("Afterwards", "act-then"), "select", "", {id: "act-then"});
      add(then, "option", "Go dormant", {value: "dormant"});
      add(then, "option", "Hand over and stop", {value: "stop"});
    }
  }

  function number(id) {
    var box = document.getElementById(id);
    if (!box || box.value.trim() === "") { return null; }
    return /^[0-9]+$/.test(box.value.trim()) ? parseInt(box.value.trim(), 10) : box.value;
  }

  function actionNow() {
    var action = {verb: asked.verb};
    if (asked.all) { action.all = true; } else { action.project = asked.project; }
    if (asked.verb === "start") {
      if (document.getElementById("act-brief").value !== "") { action.brief = document.getElementById("act-brief").value; }
      if (document.getElementById("act-pace").value !== "") { action.pace = document.getElementById("act-pace").value; }
      if (document.getElementById("act-name").value !== "") { action.name = document.getElementById("act-name").value; }
    } else if (asked.verb === "stop") {
      if (document.querySelector('input[name="act-dream"]:checked').value === "yes") {
        action.verb = "dream";
        action.then = "stop";
        action.minutes = number("act-minutes");
      } else if (number("act-wait") !== null) {
        action.wait = number("act-wait");
      }
    } else if (asked.verb === "dream") {
      action.minutes = number("act-minutes");
      action.then = document.getElementById("act-then").value;
    }
    if (action.minutes === null) { delete action.minutes; }
    return action;
  }

  function show(said) {
    command.textContent = said.command || "";
    output.textContent = (said.output || "") + (said.error || "");
    shown.hidden = false;
  }

  function trouble(text) {
    problem.textContent = text;
    problem.hidden = !text;
  }

  function working(what) {
    // what: words for what conduct is doing now, shown with the seconds so far; nothing when it has finished
    var began = Date.now();
    function tick() {
      var seconds = Math.floor((Date.now() - began) / 1000);
      progressText.textContent = what + "\u2026 " + seconds + " s";
    }
    if (ticking !== null) { clearInterval(ticking); ticking = null; }
    go.disabled = Boolean(what);
    cancel.disabled = Boolean(what);
    progress.hidden = !what;
    if (what) {
      tick();
      ticking = setInterval(tick, 1000);
    }
  }

  function send() {
    var action = actionNow();
    var mine = asked;                    // the dialog this is sent from: what becomes of it is said there or, once that is closed, in Activity alone
    working("Sending: " + title.textContent +
            (action.wait ? " (it waits up to " + action.wait + " s for the handover)" : ""));
    trouble("");
    post("/run", {action: action}).then(function (got) {
      if (asked !== mine) { return; }
      working("");
      if (!got.ok && !got.unknown) {     // podium refused it, or is busy: nothing was run, so it can be put right
        trouble(got.said.error || "podium refused that");
        return;
      }
      if (action.verb === "start" && got.said.exit === 0) { dialog.close(); return; }
      step = "done";
      options.hidden = true;
      go.hidden = true;
      cancel.textContent = "Close";
      if (got.unknown) { trouble(got.said.error); return; }
      show(got.said);
      if (got.said.exit === 0) {
        note.textContent = "Done." + (got.said.reminder ? " " + got.said.reminder : "");
        note.hidden = false;
      } else {
        trouble(got.said.exit === null ? "conduct did not finish." : "conduct failed (exit " + got.said.exit + ").");
      }
      if (got.said.log_error) { trouble((problem.textContent ? problem.textContent + " " : "") + got.said.log_error); }
    });
  }

  function open(verb, project, all, why) {
    asked = all ? {verb: verb, all: true} : {verb: verb, project: project};
    step = "options";
    title.textContent = names[verb] + " " + (all ? "every session but bernstein's" : project);
    build(verb);
    options.hidden = false;
    command.textContent = "";
    output.textContent = "";
    shown.hidden = true;
    note.hidden = true;
    waits.textContent = why || "";
    waits.hidden = !why;
    trouble("");
    working("");
    go.hidden = false;
    cancel.textContent = "Cancel";
    dialog.showModal();
  }

  document.getElementById("view").addEventListener("click", function (event) {
    var pressed = event.target.closest("button.act");
    if (pressed) {
      open(pressed.dataset.verb, pressed.dataset.project, pressed.dataset.all === "1", pressed.dataset.note);
    }
  });
  function askHere(verb, project) {
    // a symbol of the strip was pressed: its question is shown, with the focus on Cancel and not on what would be sent
    closeAsk();
    say("");
    asking = {verb: verb, project: project};
    reask();
    var shownAsk = document.querySelector('.ask[data-project="' + CSS.escape(project) + '"][data-verb="' + verb + '"] button.askno');
    if (shownAsk) { shownAsk.focus(); }
  }

  function sendAsk(pressed) {
    // what is sent is what the pressed button's own question says; another question that he has opened by the time of the answer is left as it is
    var question = pressed.closest(".ask");
    var verb = question.dataset.verb, project = question.dataset.project;
    Array.prototype.forEach.call(question.querySelectorAll("button"), function (each) { each.disabled = true; });
    post("/strip", {action: {verb: verb, project: project}}).then(function (got) {
      var still = asking && asking.verb === verb && asking.project === project;
      var why = got.ok ? "" : got.said.error || "podium refused that";
      if (still && why) {               // refused, or not known: the question stays with the reason
        asking.problem = why;
        asking.unknown = got.unknown;
      } else if (why) {
        say(project + ": " + why);
      } else if (still) {
        asking = null;
      }
      refresh();                        // the entry now says what is being done
    });
  }

  function cancelThat(button) {
    // Cancel (Request 116): no question, for it takes back what he has just pressed; conduct cancel ends the action and tells the session
    var project = button.dataset.project;
    button.disabled = true;
    post("/strip", {action: {verb: "cancel", project: button.dataset.project}}).then(function (got) {
      if (!got.ok) { say(project + ": " + (got.said.error || "podium refused that")); }
      refresh();
    });
  }

  document.getElementById("view").addEventListener("click", function (event) {
    var undo = event.target.closest("button.scancel");
    if (undo) { cancelThat(undo); return; }
    var symbol = event.target.closest("button.sact");
    if (symbol) { askHere(symbol.dataset.verb, symbol.dataset.project); return; }
    var sure = event.target.closest("button.askgo");
    if (sure) { sendAsk(sure); return; }
    if (event.target.closest("button.askno")) {
      var was = asking;
      closeAsk();
      var back = was ? document.querySelector('button.sact[data-verb="' + was.verb + '"][data-project="' + CSS.escape(was.project) + '"]') : null;
      if (back) { back.focus(); }
    }
  });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && asking) { closeAsk(); }
  });
  go.addEventListener("click", function () { if (step === "options") { send(); } });
  cancel.addEventListener("click", function () { dialog.close(); });
  dialog.addEventListener("cancel", function (event) { if (ticking !== null) { event.preventDefault(); } });     // Escape, while it is sending
  dialog.addEventListener("close", function () { asked = null; refresh(); });
  var again = document.getElementById("refresh");
  if (again) { again.addEventListener("click", refresh); }
  document.getElementById("view").addEventListener("click", function (event) {
    var link = event.target.closest ? event.target.closest("a.stripopen") : null;
    if (!link) { return; }
    event.preventDefault();      // a window of its own, narrow and at the left edge of the screen, the same one each time
    window.open(link.href, "podium-strip", "popup=yes,width=184,height=" + screen.availHeight + ",left=" + (screen.availLeft || 0) + ",top=0");
  });
  setInterval(function () {
    if (looking && Date.now() - unanswered > 45000) { old("no answer yet"); }
    if (!dialog.open && !looking) { refresh(); }
  }, 15000);
})();
