(() => {
  "use strict";

  const SAMPLE_QUESTIONS = [
    {
      question: "What planet is known as the Red Planet?",
      answers: ["Venus", "Mars", "Jupiter", "Saturn"],
      correct: 2,
    },
    {
      question: "Which element has the chemical symbol O?",
      answers: ["Gold", "Oxygen", "Silver", "Iron"],
      correct: 2,
    },
    {
      question: "How many continents are there on Earth?",
      answers: ["Five", "Six", "Seven", "Eight"],
      correct: 3,
    },
    {
      question: "Who wrote the play Romeo and Juliet?",
      answers: ["William Shakespeare", "Jane Austen", "Charles Dickens", "Mark Twain"],
      correct: 1,
    },
    {
      question: "What is the largest ocean on Earth?",
      answers: ["Atlantic Ocean", "Indian Ocean", "Arctic Ocean", "Pacific Ocean"],
      correct: 4,
    },
  ];

  /* ------------------------------------------------------------------ */
  /* Channel Tabs                                                        */
  /* ------------------------------------------------------------------ */
  const channelTabs = Array.from(document.querySelectorAll(".channel-tab"));
  const channelPanels = Array.from(document.querySelectorAll(".channel-panel"));

  function activateChannel(channelKey, focusTab = false) {
    channelTabs.forEach((tab) => {
      const active = tab.dataset.channel === channelKey;
      tab.classList.toggle("is-active", active);
      tab.setAttribute("aria-selected", active ? "true" : "false");
      tab.tabIndex = active ? 0 : -1;
      if (active && focusTab) {
        tab.focus();
      }
    });

    channelPanels.forEach((panel) => {
      panel.hidden = panel.id !== `panel-${channelKey}`;
    });
  }

  channelTabs.forEach((tab, index) => {
    tab.addEventListener("click", () => activateChannel(tab.dataset.channel));
    tab.addEventListener("keydown", (event) => {
      if (event.key === "ArrowRight" || event.key === "ArrowDown") {
        event.preventDefault();
        const next = channelTabs[(index + 1) % channelTabs.length];
        activateChannel(next.dataset.channel, true);
      } else if (event.key === "ArrowLeft" || event.key === "ArrowUp") {
        event.preventDefault();
        const prev = channelTabs[(index - 1 + channelTabs.length) % channelTabs.length];
        activateChannel(prev.dataset.channel, true);
      } else if (event.key === "Home") {
        event.preventDefault();
        activateChannel(channelTabs[0].dataset.channel, true);
      } else if (event.key === "End") {
        event.preventDefault();
        activateChannel(channelTabs[channelTabs.length - 1].dataset.channel, true);
      }
    });
  });

  document.querySelectorAll("[data-select-tab]").forEach((trigger) => {
    trigger.addEventListener("click", () => {
      const target = trigger.getAttribute("data-select-tab");
      if (target) {
        activateChannel(target);
      }
    });
  });

  /* ------------------------------------------------------------------ */
  /* Demo View Switcher & Interactive Overlay Preview                    */
  /* ------------------------------------------------------------------ */
  const demoTabs = Array.from(document.querySelectorAll("[data-demo-view]"));
  const gifPanel = document.getElementById("demo-panel-gif");
  const interactivePanel = document.getElementById("demo-panel-interactive");
  const simControls = document.getElementById("sim-controls");
  const simQuestionEl = document.getElementById("sim-question");
  const simAnswersEl = document.getElementById("sim-answers");
  const simClockEl = document.getElementById("sim-clock");
  const simMetaEl = document.getElementById("sim-meta");
  const simRevealBtn = document.getElementById("sim-reveal");
  const simPrevBtn = document.getElementById("sim-prev");
  const simNextBtn = document.getElementById("sim-next");
  const simAutoplayBtn = document.getElementById("sim-autoplay");
  const simThemeSelect = document.getElementById("sim-theme");

  if (simThemeSelect && interactivePanel) {
    simThemeSelect.addEventListener("change", () => {
      interactivePanel.setAttribute("data-theme", simThemeSelect.value);
    });
  }

  let simIndex = 0;
  let simRevealed = false;
  let simAutoplay = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let simSecondsRemaining = 288;
  let simTimer = null;
  let simClockTimer = null;

  function formatClock(totalSeconds) {
    const safe = Math.max(0, totalSeconds);
    const mins = Math.floor(safe / 60);
    const secs = safe % 60;
    return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
  }

  function renderSimulation() {
    if (!simQuestionEl || !simAnswersEl || !simMetaEl) return;
    const item = SAMPLE_QUESTIONS[simIndex];
    simQuestionEl.textContent = item.question;

    const boxes = Array.from(simAnswersEl.querySelectorAll(".sim-answer-box"));
    boxes.forEach((box, idx) => {
      box.textContent = item.answers[idx];
      const isCorrect = idx + 1 === item.correct;
      box.classList.toggle("is-highlighted", simRevealed && isCorrect);
    });

    if (simRevealBtn) {
      simRevealBtn.textContent = simRevealed ? "Hide Answer" : "Reveal Answer";
    }
    simMetaEl.textContent = `Sample ${simIndex + 1} of ${SAMPLE_QUESTIONS.length} · ${
      simRevealed ? "Answer reveal" : "Question phase"
    }`;
  }

  function stopSimTimers() {
    if (simTimer) {
      window.clearTimeout(simTimer);
      simTimer = null;
    }
    if (simClockTimer) {
      window.clearInterval(simClockTimer);
      simClockTimer = null;
    }
  }

  function scheduleSimStep() {
    if (simTimer) {
      window.clearTimeout(simTimer);
      simTimer = null;
    }
    if (!simAutoplay || !interactivePanel || interactivePanel.hidden) return;

    const delayMs = simRevealed ? 2600 : 4200;
    simTimer = window.setTimeout(() => {
      if (!simRevealed) {
        simRevealed = true;
      } else {
        simRevealed = false;
        simIndex = (simIndex + 1) % SAMPLE_QUESTIONS.length;
      }
      renderSimulation();
      scheduleSimStep();
    }, delayMs);
  }

  function startInteractiveLoop() {
    stopSimTimers();
    renderSimulation();
    if (simClockEl) {
      simClockEl.textContent = formatClock(simSecondsRemaining);
      simClockTimer = window.setInterval(() => {
        simSecondsRemaining = simSecondsRemaining <= 15 ? 288 : simSecondsRemaining - 1;
        simClockEl.textContent = formatClock(simSecondsRemaining);
      }, 1000);
    }
    scheduleSimStep();
  }

  function setDemoView(view) {
    const isInteractive = view === "interactive";
    demoTabs.forEach((tab) => {
      const active = tab.dataset.demoView === view;
      tab.classList.toggle("is-active", active);
      tab.setAttribute("aria-selected", active ? "true" : "false");
    });

    if (gifPanel) gifPanel.hidden = isInteractive;
    if (interactivePanel) interactivePanel.hidden = !isInteractive;
    if (simControls) simControls.hidden = !isInteractive;

    if (isInteractive) {
      startInteractiveLoop();
    } else {
      stopSimTimers();
    }
  }

  demoTabs.forEach((tab) => {
    tab.addEventListener("click", () => setDemoView(tab.dataset.demoView));
  });

  if (simRevealBtn) {
    simRevealBtn.addEventListener("click", () => {
      simRevealed = !simRevealed;
      renderSimulation();
      scheduleSimStep();
    });
  }

  if (simPrevBtn) {
    simPrevBtn.addEventListener("click", () => {
      simIndex = (simIndex - 1 + SAMPLE_QUESTIONS.length) % SAMPLE_QUESTIONS.length;
      simRevealed = false;
      renderSimulation();
      scheduleSimStep();
    });
  }

  if (simNextBtn) {
    simNextBtn.addEventListener("click", () => {
      simIndex = (simIndex + 1) % SAMPLE_QUESTIONS.length;
      simRevealed = false;
      renderSimulation();
      scheduleSimStep();
    });
  }

  if (simAutoplayBtn) {
    simAutoplayBtn.setAttribute("aria-pressed", simAutoplay ? "true" : "false");
    simAutoplayBtn.textContent = simAutoplay ? "Pause Auto-Cycle" : "Resume Auto-Cycle";
    simAutoplayBtn.addEventListener("click", () => {
      simAutoplay = !simAutoplay;
      simAutoplayBtn.setAttribute("aria-pressed", simAutoplay ? "true" : "false");
      simAutoplayBtn.textContent = simAutoplay ? "Pause Auto-Cycle" : "Resume Auto-Cycle";
      scheduleSimStep();
    });
  }

  /* ------------------------------------------------------------------ */
  /* Copy Buttons                                                        */
  /* ------------------------------------------------------------------ */
  document.querySelectorAll(".copy-btn").forEach((button) => {
    button.addEventListener("click", async () => {
      const text = button.getAttribute("data-copy") || "";
      if (!text) return;
      const original = button.textContent;
      try {
        await navigator.clipboard.writeText(text);
        button.textContent = "Copied!";
      } catch {
        button.textContent = "Select & Copy";
      }
      window.setTimeout(() => {
        button.textContent = original;
      }, 1800);
    });
  });

  /* ------------------------------------------------------------------ */
  /* Video Capacity Estimator                                            */
  /* Matches trivia_countdown/lib/trivia.py max_full_questions_for_video */
  /* ------------------------------------------------------------------ */
  const calcMinutes = document.getElementById("calc-minutes");
  const calcSeconds = document.getElementById("calc-seconds");
  const calcQdur = document.getElementById("calc-qdur");
  const calcAdur = document.getElementById("calc-adur");
  const calcResult = document.getElementById("calc-result");
  const calcDetail = document.getElementById("calc-detail");

  const DEFAULT_START_DELAY = 10.0;
  const DEFAULT_END_EARLY = 15.0;

  function updateCapacity() {
    if (!calcMinutes || !calcSeconds || !calcQdur || !calcAdur || !calcResult || !calcDetail) {
      return;
    }
    const mins = Math.max(0, Number(calcMinutes.value) || 0);
    const secs = Math.max(0, Number(calcSeconds.value) || 0);
    const qDur = Math.max(0.5, Number(calcQdur.value) || 10);
    const aDur = Math.max(0.5, Number(calcAdur.value) || 2.5);

    const totalSeconds = mins * 60 + secs;
    const usable = totalSeconds - DEFAULT_START_DELAY - DEFAULT_END_EARLY;
    const perQuestion = qDur + aDur;
    const count = usable > 0 ? Math.floor(usable / perQuestion) : 0;

    calcResult.textContent = String(count);
    const labelTime = `${mins}:${String(Math.floor(secs)).padStart(2, "0")}`;
    if (usable <= 0) {
      calcDetail.textContent = `video is shorter than the 25s default start/end buffers`;
    } else {
      calcDetail.textContent = `full ${count === 1 ? "question fits" : "questions fit"} in a ${labelTime} video (${Math.round(
        usable
      )}s usable window)`;
    }
  }

  [calcMinutes, calcSeconds, calcQdur, calcAdur].forEach((input) => {
    if (input) {
      input.addEventListener("input", updateCapacity);
    }
  });
  updateCapacity();

  /* ------------------------------------------------------------------ */
  /* Progressive Enhancement from releases.json                          */
  /* ------------------------------------------------------------------ */
  fetch("./releases.json")
    .then((response) => (response.ok ? response.json() : null))
    .then((data) => {
      if (!data || !data.channels) return;
      Object.entries(data.channels).forEach(([key, channel]) => {
        if (channel && channel.badge) {
          document.querySelectorAll(`[data-channel-badge="${key}"]`).forEach((el) => {
            el.textContent = channel.badge;
          });
        }
      });
      if (data.channels.macos_dmg) {
        const mac = data.channels.macos_dmg;
        const dl = document.querySelector('[data-release-link="macos_dmg.download_url"]');
        if (dl && mac.download_url) dl.setAttribute("href", mac.download_url);
        const rel = document.querySelector('[data-release-link="macos_dmg.release_url"]');
        if (rel && mac.release_url) rel.setAttribute("href", mac.release_url);
      }
    })
    .catch(() => {
      /* Static HTML fallbacks remain accurate even when opened via file:// */
    });
})();
