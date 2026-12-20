/* Winter Kit Planner - frontend.
 *
 * Four small steps, then one plan. Plain DOM, no framework, no build step.
 * API: POST /api/plan locally, or the API Gateway URL in config.js.
 */
(function () {
  "use strict";

  var LIMITS = {
    adults: [0, 20],
    children: [0, 20],
    elderly: [0, 20],
    infants: [0, 20],
    bedding: [0, 60],
    layers: [0, 10]
  };

  var state = {
    step: 1,
    adults: 2,
    children: 0,
    elderly: 0,
    infants: 0,
    temp: "",
    zone: "",
    power: "",
    heating: "",
    fuelIndoor: false,
    water: "",
    bedding: 0,
    layers: 1,
    hotBag: false,
    respiratory: false,
    budget: ""
  };

  var ITEM_ICONS = {
    blanket: "i-blanket",
    thermal_set: "i-shirt",
    room_heater: "i-heater",
    hot_water_bag: "i-thermo",
    co_alarm: "i-alert",
    room_seal: "i-info",
    geyser: "i-flame"
  };

  var PRIORITY_WORDS = { 1: "Buy first", 2: "Important", 3: "If budget allows" };

  var SEVERITY_WORDS = {
    severe: "very cold nights",
    cold: "cold nights",
    moderate: "mild nights"
  };

  var FIELD_NAMES = {
    "household.adults": "Adults at home",
    "household.children": "Children at home",
    "household.elderly": "Elderly people at home",
    "household.infants": "Infants at home",
    "climate.night_temp_c or climate.zone": "How cold the nights get",
    "climate.power_reliability": "Power cuts",
    "heating.primary": "Heating at home",
    "heating.water_heating": "Hot water",
    "supplies.bedding_units": "Blankets you own",
    "supplies.warm_layers_per_person": "Warm clothes you own",
    "budget_inr": "Your budget"
  };

  var formView = document.getElementById("form-view");
  var resultsView = document.getElementById("results-view");
  var resultsRoot = document.getElementById("results-root");
  var progressFill = document.getElementById("progress-fill");
  var stepLabel = document.getElementById("step-label");
  var backBtn = document.getElementById("back-btn");
  var nextBtn = document.getElementById("next-btn");
  var formError = document.getElementById("form-error");
  var step1Error = document.getElementById("step1-error");
  var tempInput = document.getElementById("temp");
  var budgetInput = document.getElementById("budget");

  function icon(id, cls) {
    var svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("class", "icon" + (cls ? " " + cls : ""));
    svg.setAttribute("aria-hidden", "true");
    var use = document.createElementNS("http://www.w3.org/2000/svg", "use");
    use.setAttribute("href", "#" + id);
    svg.appendChild(use);
    return svg;
  }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function inr(value) {
    var n = Math.round(Number(value) || 0);
    var text = String(Math.abs(n));
    if (text.length <= 3) return (n < 0 ? "-" : "") + text;
    var head = text.slice(0, -3);
    var tail = text.slice(-3);
    var parts = [];
    while (head.length > 2) {
      parts.unshift(head.slice(-2));
      head = head.slice(0, -2);
    }
    if (head) parts.unshift(head);
    return (n < 0 ? "-" : "") + parts.join(",") + "," + tail;
  }

  function rupees(value) {
    return "\u20B9" + inr(value);
  }

  /* ---------------- wizard ---------------- */

  function showStep(step) {
    state.step = Math.min(4, Math.max(1, step));
    var steps = document.querySelectorAll(".step");
    for (var i = 0; i < steps.length; i++) {
      steps[i].hidden = Number(steps[i].dataset.step) !== state.step;
    }
    progressFill.style.width = (state.step / 4) * 100 + "%";
    stepLabel.textContent = "Step " + state.step + " of 4";
    backBtn.hidden = state.step === 1;
    nextBtn.textContent = "";
    nextBtn.appendChild(document.createTextNode(state.step === 4 ? "See my plan " : "Next "));
    nextBtn.appendChild(icon("i-right"));
    formError.hidden = true;
    step1Error.hidden = true;
  }

  function syncCounters() {
    var counters = document.querySelectorAll(".counter");
    for (var i = 0; i < counters.length; i++) {
      var field = counters[i].dataset.field;
      var output = counters[i].querySelector("[data-value]");
      if (output) output.textContent = String(state[field]);
    }
  }

  function syncOptions() {
    var options = document.querySelectorAll(".option");
    for (var i = 0; i < options.length; i++) {
      var option = options[i];
      var group = option.dataset.group;
      var selected = state[group] === option.dataset.value;
      option.classList.toggle("selected", selected);
      option.setAttribute("aria-pressed", selected ? "true" : "false");
    }
    document.getElementById("fuel-indoor-row").hidden = state.heating !== "fuel_heater";
    document.getElementById("fuel-indoor").checked = state.fuelIndoor;
  }

  function syncInputs() {
    tempInput.value = state.temp;
    budgetInput.value = state.budget;
    document.getElementById("hot-bag").checked = state.hotBag;
    document.getElementById("respiratory").checked = state.respiratory;
  }

  document.addEventListener("click", function (event) {
    var counterBtn = event.target.closest("[data-step-btn]");
    if (counterBtn) {
      var counter = counterBtn.closest(".counter");
      var field = counter.dataset.field;
      var limits = LIMITS[field] || [0, 20];
      var next = Number(state[field]) + Number(counterBtn.dataset.stepBtn);
      state[field] = Math.min(limits[1], Math.max(limits[0], next));
      syncCounters();
      step1Error.hidden = true;
      return;
    }

    var option = event.target.closest(".option");
    if (option) {
      var group = option.dataset.group;
      var value = option.dataset.value;
      state[group] = state[group] === value ? "" : value;
      if (group === "zone" && state.zone) state.temp = "";
      syncOptions();
      syncInputs();
      return;
    }

    var chip = event.target.closest("[data-budget]");
    if (chip) {
      state.budget = chip.dataset.budget;
      syncInputs();
      budgetInput.focus();
    }
  });

  tempInput.addEventListener("input", function () {
    state.temp = tempInput.value;
    if (state.temp !== "" && state.zone) {
      state.zone = "";
      syncOptions();
    }
  });

  budgetInput.addEventListener("input", function () {
    state.budget = budgetInput.value;
  });

  document.getElementById("hot-bag").addEventListener("change", function (e) {
    state.hotBag = e.target.checked;
  });

  document.getElementById("respiratory").addEventListener("change", function (e) {
    state.respiratory = e.target.checked;
  });

  document.getElementById("fuel-indoor").addEventListener("change", function (e) {
    state.fuelIndoor = e.target.checked;
  });

  backBtn.addEventListener("click", function () {
    showStep(state.step - 1);
  });

  nextBtn.addEventListener("click", function () {
    if (state.step === 1 && Number(state.adults) < 1) {
      step1Error.hidden = false;
      return;
    }
    if (state.step < 4) {
      showStep(state.step + 1);
      return;
    }
    submit();
  });

  /* ---------------- payload ---------------- */

  function buildPayload() {
    var payload = {
      household: {
        adults: Number(state.adults),
        children: Number(state.children),
        elderly: Number(state.elderly),
        infants: Number(state.infants)
      },
      supplies: {
        bedding_units: Number(state.bedding),
        warm_layers_per_person: Number(state.layers),
        hot_water_bag: Boolean(state.hotBag)
      },
      health: { respiratory_condition: Boolean(state.respiratory) }
    };

    var climate = {};
    if (state.temp !== "" && Number.isFinite(Number(state.temp))) climate.night_temp_c = Number(state.temp);
    if (state.zone) climate.zone = state.zone;
    if (state.power) climate.power_reliability = state.power;
    if (Object.keys(climate).length) payload.climate = climate;

    var heating = {};
    if (state.heating) heating.primary = state.heating;
    if (state.water) heating.water_heating = state.water;
    if (state.heating === "fuel_heater") heating.fuel_used_indoors = Boolean(state.fuelIndoor);
    if (Object.keys(heating).length) payload.heating = heating;

    if (state.budget !== "" && Number.isFinite(Number(state.budget))) payload.budget_inr = Number(state.budget);

    return payload;
  }

  function submit() {
    formError.hidden = true;
    nextBtn.disabled = true;
    nextBtn.textContent = "Building your plan...";

    var base = (window.APP_CONFIG && window.APP_CONFIG.API_BASE ? window.APP_CONFIG.API_BASE : "").replace(/\/+$/, "");
    var url = base ? base + "/plan" : "/api/plan";

    fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(buildPayload())
    })
      .then(function (response) {
        return response.text().then(function (text) {
          var data;
          try {
            data = JSON.parse(text);
          } catch (err) {
            throw new Error("The server answered " + response.status + " but not with a plan.");
          }
          if (!response.ok && data.status !== "invalid_input") {
            throw new Error("The server answered " + response.status + ".");
          }
          return data;
        });
      })
      .then(function (data) {
        renderResults(data);
        formView.hidden = true;
        resultsView.hidden = false;
        if (new URLSearchParams(window.location.search).get("open") === "1") {
          var first = resultsRoot.querySelector(".item");
          if (first) first.open = true;
        }
        window.scrollTo(0, 0);
      })
      .catch(function (error) {
        formView.hidden = false;
        resultsView.hidden = true;
        showStep(state.step);
        formError.textContent = "Could not build the plan. " + error.message + " Please try again.";
        formError.hidden = false;
      })
      .then(function () {
        nextBtn.disabled = false;
        nextBtn.textContent = "";
        nextBtn.appendChild(document.createTextNode(state.step === 4 ? "See my plan " : "Next "));
        nextBtn.appendChild(icon("i-right"));
      });
  }

  /* ---------------- results ---------------- */

  function clear(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function renderResults(data) {
    clear(resultsRoot);

    var plan = data.plan || [];
    var cost = data.cost || {};
    var budget = data.budget || {};
    var missing = data.missing_information || [];
    var severity = (data.severity && data.severity.level) || "cold";
    var people = (data.household && data.household.people) || 0;

    if (data.status === "invalid_input") {
      resultsRoot.appendChild(errorHero(data));
      return;
    }

    var ok = data.status === "ok";
    var hero = el("section", "hero");
    hero.dataset.status = data.status;

    var heroIcon = el("div", "hero-icon");
    heroIcon.appendChild(icon(ok ? "i-check" : "i-alert"));
    hero.appendChild(heroIcon);

    if (plan.length === 0 && ok) {
      hero.appendChild(el("h1", "hero-title", "You are covered"));
      hero.appendChild(el("p", "hero-sub", "Nothing needs buying for the answers you gave."));
    } else {
      hero.appendChild(el("h1", "hero-title", ok ? "Your plan is ready" : "Almost there"));
      var sub = plan.length + (plan.length === 1 ? " thing to buy" : " things to buy");
      sub += " \u00b7 " + people + (people === 1 ? " person" : " people") + " \u00b7 " + (SEVERITY_WORDS[severity] || "cold nights");
      hero.appendChild(el("p", "hero-sub", sub));
    }

    if (plan.length) {
      hero.appendChild(el("p", "cost-label", "Estimated cost"));
      hero.appendChild(el("div", "cost-big", rupees(cost.total_low_inr) + " \u2013 " + rupees(cost.total_high_inr)));
    }

    var badge = budgetBadge(budget);
    if (badge) hero.appendChild(badge);
    resultsRoot.appendChild(hero);

    if (plan.length) {
      var stats = el("div", "stats");
      stats.appendChild(stat("Essentials only", rupees(cost.essential_low_inr) + " \u2013 " + rupees(cost.essential_high_inr)));
      stats.appendChild(
        stat(
          "Your budget",
          budget.budget_inr === null || budget.budget_inr === undefined ? "Not set" : rupees(budget.budget_inr)
        )
      );
      resultsRoot.appendChild(stats);

      resultsRoot.appendChild(el("h2", "section-title", "Buy in this order"));
      resultsRoot.appendChild(el("p", "tiny", "Tap a row to see why."));
      var list = el("div", "list");
      plan.forEach(function (item) {
        list.appendChild(itemCard(item, budget));
      });
      resultsRoot.appendChild(list);
    }

    if (budget.fallbacks && budget.fallbacks.length) {
      var money = el("details", "more");
      var moneySummary = el("summary");
      moneySummary.appendChild(document.createTextNode("If money is tight"));
      moneySummary.appendChild(icon("i-chevron"));
      money.appendChild(moneySummary);
      var moneyBody = el("div", "more-body");
      var moneyList = el("ul");
      budget.fallbacks.forEach(function (text) {
        moneyList.appendChild(el("li", null, text));
      });
      moneyBody.appendChild(moneyList);
      money.appendChild(moneyBody);
      resultsRoot.appendChild(money);
    }

    if (missing.length) {
      var warn = el("section", "panel warn");
      var warnTitle = el("p", "panel-title");
      warnTitle.appendChild(icon("i-alert"));
      warnTitle.appendChild(
        document.createTextNode(
          missing.length === 1 ? "One answer we did not guess" : missing.length + " answers we did not guess"
        )
      );
      warn.appendChild(warnTitle);
      var warnList = el("ul");
      missing.forEach(function (entry) {
        var li = el("li");
        li.appendChild(el("span", "field-name", FIELD_NAMES[entry.field] || entry.field));
        li.appendChild(document.createTextNode(" \u2014 " + entry.why_it_matters));
        warnList.appendChild(li);
      });
      warn.appendChild(warnList);
      resultsRoot.appendChild(warn);
    }

    if (data.safety_notes && data.safety_notes.length) {
      var safety = el("section", "panel safety");
      var safetyTitle = el("p", "panel-title");
      safetyTitle.appendChild(icon("i-check"));
      safetyTitle.appendChild(document.createTextNode("Keep in mind"));
      safety.appendChild(safetyTitle);
      var safetyList = el("ul");
      data.safety_notes.forEach(function (note) {
        safetyList.appendChild(el("li", null, note));
      });
      safety.appendChild(safetyList);
      resultsRoot.appendChild(safety);
    }

    resultsRoot.appendChild(moreDetails(data));

    var actions = el("div", "result-actions");
    var edit = el("button", "btn primary");
    edit.type = "button";
    edit.appendChild(icon("i-edit"));
    edit.appendChild(document.createTextNode(" Change answers"));
    edit.addEventListener("click", function () {
      resultsView.hidden = true;
      formView.hidden = false;
      showStep(1);
      window.scrollTo(0, 0);
    });
    var again = el("button", "btn ghost");
    again.type = "button";
    again.appendChild(document.createTextNode("Start over"));
    again.addEventListener("click", function () {
      resetState();
      resultsView.hidden = true;
      formView.hidden = false;
      showStep(1);
      window.scrollTo(0, 0);
    });
    actions.appendChild(edit);
    actions.appendChild(again);
    resultsRoot.appendChild(actions);
  }

  function stat(label, value) {
    var box = el("div", "stat");
    box.appendChild(el("span", null, label));
    box.appendChild(el("strong", null, value));
    return box;
  }

  function budgetBadge(budget) {
    var verdict = budget.verdict;
    if (!verdict) return null;
    var badge = el("div", "badge");
    var text;
    var tone;
    if (verdict === "within_budget") {
      tone = "green";
      text = "Fits your " + rupees(budget.budget_inr) + " budget";
      badge.appendChild(icon("i-check"));
    } else if (verdict === "within_budget_at_low_estimates") {
      tone = "amber";
      text = "Fits only if prices stay at the low end";
      badge.appendChild(icon("i-info"));
    } else if (verdict === "short") {
      tone = "red";
      text = rupees(budget.shortfall_inr) + " short of the full plan";
      badge.appendChild(icon("i-alert"));
    } else {
      tone = "grey";
      text = "No budget set, so we did not judge what fits";
      badge.appendChild(icon("i-info"));
    }
    badge.dataset.tone = tone;
    badge.appendChild(document.createTextNode(" " + text));
    return badge;
  }

  function itemCard(item, budget) {
    var details = el("details", "item");

    var summary = el("summary");
    var iconBox = el("span", "item-icon");
    iconBox.appendChild(icon(ITEM_ICONS[item.item_key] || "i-blanket"));
    summary.appendChild(iconBox);

    var main = el("span", "item-main");
    main.appendChild(el("span", "item-name", item.item));
    var quantity = item.quantity === 1 ? "1 " + item.unit : item.quantity + " " + item.unit + "s";
    main.appendChild(
      el(
        "span",
        "item-meta",
        "Buy " + quantity + " \u00b7 " + rupees(item.line_cost_inr.low) + "\u2013" + rupees(item.line_cost_inr.high)
      )
    );
    summary.appendChild(main);

    var prio = el("span", "prio", PRIORITY_WORDS[item.priority] || item.priority_label);
    prio.dataset.p = String(item.priority);
    summary.appendChild(prio);
    summary.appendChild(icon("i-chevron", "chev"));
    details.appendChild(summary);

    var body = el("div", "item-body");
    var why = el("ul", "why");
    (item.reasons || []).forEach(function (reason) {
      why.appendChild(el("li", null, reason));
    });
    body.appendChild(why);

    var facts = el("div", "facts");
    (item.evidence || []).forEach(function (fact) {
      facts.appendChild(el("span", "fact", fact));
    });
    body.appendChild(facts);

    var afford = el("p", "afford");
    var stateText;
    if (item.affordability === "covered") {
      stateText = "Fits your budget";
    } else if (item.affordability === "partial") {
      stateText = "Your budget covers " + item.affordable_quantity + " of " + item.quantity;
    } else if (item.affordability === "not_covered") {
      stateText = "Not in this budget yet";
    } else {
      stateText = "No budget set, so this was not judged";
    }
    afford.dataset.state = item.affordability || "unknown";
    afford.textContent = stateText;
    body.appendChild(afford);

    if (item.confidence === "assumed") {
      body.appendChild(el("p", "tiny", "We assumed you own none of these."));
    }

    details.appendChild(body);
    return details;
  }

  function moreDetails(data) {
    var details = el("details", "more");
    var summary = el("summary");
    summary.appendChild(document.createTextNode("How this plan was made"));
    summary.appendChild(icon("i-chevron"));
    details.appendChild(summary);

    var body = el("div", "more-body");
    if (data.assumptions && data.assumptions.length) {
      var list = el("ul");
      data.assumptions.forEach(function (text) {
        list.appendChild(el("li", null, text));
      });
      body.appendChild(list);
    }
    body.appendChild(el("p", null, data.disclaimer || ""));
    if (data.price_basis) body.appendChild(el("p", null, data.price_basis));
    details.appendChild(body);
    return details;
  }

  function errorHero(data) {
    var hero = el("section", "hero");
    hero.dataset.status = "invalid_input";
    var heroIcon = el("div", "hero-icon");
    heroIcon.appendChild(icon("i-alert"));
    hero.appendChild(heroIcon);
    hero.appendChild(el("h1", "hero-title", "Some answers need fixing"));
    var list = el("ul", "why");
    (data.errors || []).forEach(function (error) {
      list.appendChild(el("li", null, (FIELD_NAMES[error.field] || error.field) + ": " + error.message));
    });
    hero.appendChild(list);
    var actions = el("div", "result-actions");
    var back = el("button", "btn primary");
    back.type = "button";
    back.textContent = "Go back";
    back.addEventListener("click", function () {
      resultsView.hidden = true;
      formView.hidden = false;
      showStep(1);
    });
    actions.appendChild(back);
    hero.appendChild(actions);
    return hero;
  }

  /* ---------------- demo + start ---------------- */

  function fillSample() {
    state.adults = 2;
    state.children = 1;
    state.elderly = 1;
    state.infants = 0;
    state.temp = "4";
    state.zone = "";
    state.power = "frequent_outages";
    state.heating = "none";
    state.fuelIndoor = false;
    state.water = "none";
    state.bedding = 2;
    state.layers = 1;
    state.hotBag = false;
    state.respiratory = true;
    state.budget = "5000";
    syncCounters();
    syncOptions();
    syncInputs();
  }

  function resetState() {
    state.adults = 2;
    state.children = 0;
    state.elderly = 0;
    state.infants = 0;
    state.temp = "";
    state.zone = "";
    state.power = "";
    state.heating = "";
    state.fuelIndoor = false;
    state.water = "";
    state.bedding = 0;
    state.layers = 1;
    state.hotBag = false;
    state.respiratory = false;
    state.budget = "";
    syncCounters();
    syncOptions();
    syncInputs();
  }

  syncCounters();
  syncOptions();
  syncInputs();
  showStep(1);

  var demo = new URLSearchParams(window.location.search).get("demo");
  if (demo === "1") {
    fillSample();
    submit();
  } else if (demo === "2") {
    resetState();
    state.adults = 3;
    state.temp = "6";
    syncCounters();
    syncInputs();
    submit();
  } else if (demo === "3") {
    // screenshot helpers: the wizard with sample values on a given step
    fillSample();
    showStep(2);
  } else if (demo === "4") {
    fillSample();
    showStep(1);
  } else if (demo === "5") {
    fillSample();
    showStep(3);
  } else if (demo === "6") {
    fillSample();
    showStep(4);
  }
})();
