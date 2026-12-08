/* Local, dependency-free enhancement for the generated portfolio pages.
 * Every view below is readable without this file: the script only adds
 * topic filters, expand/collapse controls, and a dated timeline navigator.
 * No network requests, no storage, no third-party code.
 */
(function () {
  "use strict";

  var doc = document;
  doc.documentElement.classList.add("pf-js");

  var reduceMotion =
    typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var scrollBehavior = reduceMotion ? "auto" : "smooth";

  function show(element) {
    if (element) {
      element.hidden = false;
    }
  }

  function setPressed(button, pressed) {
    button.setAttribute("aria-pressed", pressed ? "true" : "false");
  }

  function plural(count, one, many) {
    return count + " " + (count === 1 ? one : many);
  }

  function initFilter(kind) {
    var controls = doc.querySelector('[data-pf-controls="' + kind + '"]');
    if (!controls) {
      return;
    }
    show(controls);

    var buttons = Array.prototype.slice.call(
      controls.querySelectorAll('[data-pf-filter="' + kind + '"]')
    );
    var itemSelector = kind === "project" ? "[data-pf-project]" : "[data-pf-cap]";
    var groupSelector = kind === "project" ? "[data-pf-project-group]" : "[data-pf-cap-group]";
    var items = Array.prototype.slice.call(doc.querySelectorAll(itemSelector));
    var groups = Array.prototype.slice.call(doc.querySelectorAll(groupSelector));
    var status = doc.querySelector('[data-pf-status="' + kind + '"]');

    function topicsOf(item) {
      if (item.hasAttribute("data-topics")) {
        return item.getAttribute("data-topics").split(/\s+/).filter(Boolean);
      }
      return [item.getAttribute("data-topic")].filter(Boolean);
    }

    function apply(value, label) {
      var visible = 0;
      var uniqueSlugs = {};
      items.forEach(function (item) {
        var match = value === "all" || topicsOf(item).indexOf(value) !== -1;
        item.hidden = !match;
        if (match) {
          var slug = item.getAttribute("data-slug");
          if (slug) {
            uniqueSlugs[slug] = true;
          } else {
            visible += 1;
          }
        }
      });
      visible += Object.keys(uniqueSlugs).length;
      groups.forEach(function (group) {
        var groupItems = Array.prototype.slice.call(group.querySelectorAll(itemSelector));
        var shown = groupItems.filter(function (item) {
          return !item.hidden;
        }).length;
        var inSelectedTopic =
          value === "all" || group.getAttribute("data-topic-group") === value;
        group.hidden = !inSelectedTopic || shown === 0;
        var count = group.querySelector("[data-pf-count]");
        if (count) {
          count.textContent =
            kind === "project" ? plural(shown, "project", "projects") : plural(shown, "capability", "capabilities");
        }
      });
      buttons.forEach(function (button) {
        setPressed(button, button.getAttribute("data-value") === value);
      });
      if (status) {
        var noun = kind === "project" ? plural(visible, "project", "projects") : plural(visible, "capability", "capabilities");
        status.textContent = "Showing " + noun + " in " + label + ".";
      }
    }

    buttons.forEach(function (button) {
      button.addEventListener("click", function () {
        var value = button.getAttribute("data-value");
        var label = value === "all" ? "every expertise topic" : button.textContent.trim();
        apply(value, label);
      });
    });

    var expand = controls.querySelector("[data-pf-expand-all]");
    var details = Array.prototype.slice.call(doc.querySelectorAll(".pf-project-details"));
    if (expand && details.length) {
      expand.addEventListener("click", function () {
        var anyClosed = details.some(function (detail) {
          return !detail.open;
        });
        details.forEach(function (detail) {
          detail.open = anyClosed;
        });
        expand.textContent = anyClosed ? "Collapse all" : "Expand all";
        setPressed(expand, anyClosed);
      });
    } else if (expand) {
      expand.hidden = true;
    }
  }

  function initTimeline() {
    var root = doc.querySelector("[data-pf-timeline]");
    if (!root) {
      return;
    }
    var entries = Array.prototype.slice.call(
      root.querySelectorAll("[data-pf-timeline-entry]")
    );
    if (!entries.length) {
      return;
    }
    var nav = root.querySelector("[data-pf-timeline-nav]");
    var dates = root.querySelector("[data-pf-timeline-dates]");
    var status = root.querySelector("[data-pf-timeline-status]");
    if (!nav || !dates) {
      return;
    }
    show(nav);
    show(status);

    var current = 0;
    var buttons = entries.map(function (entry, index) {
      var button = doc.createElement("button");
      button.type = "button";
      button.className = "pf-timeline-date";
      button.textContent = entry.getAttribute("data-date");
      button.setAttribute("aria-label", "Show the entry from " + entry.getAttribute("data-date"));
      button.addEventListener("click", function () {
        select(index, true);
      });
      dates.appendChild(button);
      return button;
    });

    var steps = Array.prototype.slice.call(
      root.querySelectorAll("[data-pf-timeline-step]")
    );

    function select(index, shouldScroll) {
      if (index < 0) {
        index = 0;
      }
      if (index >= entries.length) {
        index = entries.length - 1;
      }
      current = index;
      buttons.forEach(function (button, position) {
        var selected = position === current;
        button.classList.toggle("is-current", selected);
        button.setAttribute("aria-current", selected ? "true" : "false");
      });
      entries.forEach(function (entry, position) {
        entry.classList.toggle("is-current", position === current);
      });
      steps.forEach(function (button) {
        var target = current + Number(button.getAttribute("data-pf-timeline-step"));
        var atEnd = target < 0 || target >= entries.length;
        button.setAttribute("aria-disabled", atEnd ? "true" : "false");
      });
      if (status) {
        status.textContent =
          "Entry " + (current + 1) + " of " + entries.length + ": " + entries[current].getAttribute("data-date");
      }
      if (shouldScroll) {
        entries[current].scrollIntoView({ behavior: scrollBehavior, block: "nearest" });
      }
    }

    steps.forEach(function (button) {
      button.addEventListener("click", function () {
        if (button.getAttribute("aria-disabled") === "true") {
          return;
        }
        select(current + Number(button.getAttribute("data-pf-timeline-step")), true);
      });
    });

    dates.addEventListener("keydown", function (event) {
      if (event.key === "ArrowLeft") {
        event.preventDefault();
        select(current - 1, true);
        if (buttons[current]) {
          buttons[current].focus();
        }
      } else if (event.key === "ArrowRight") {
        event.preventDefault();
        select(current + 1, true);
        if (buttons[current]) {
          buttons[current].focus();
        }
      }
    });

    select(0, false);
  }

  function boot() {
    initFilter("project");
    initFilter("cap");
    initTimeline();
  }

  if (doc.readyState === "loading") {
    doc.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
