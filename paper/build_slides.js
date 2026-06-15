/**
 * build_slides.js
 *
 * Generates Team13_Anomaly_Detection_Slides.pptx — a 22-slide deck for the
 * Team 13 presentation on "Anomaly Detection for Time Series Data".
 *
 * Run with:  node build_slides.js
 *
 * Slide budget:
 *   1                  title (dark)
 *   2–6   Simelia       Section 1 — foundations + classical baselines
 *   7–11  Mubashar      Section 2 — reconstruction + forecasting DL
 *  12–16  Harun         Section 3 — transformer-based methods
 *  17–21  Rayhanul      Section 4 — graphs, SSL, team verdict
 *  22                  closing (dark)
 *
 * Each content slide aims at ≤30 words on screen; the speaker script lives
 * in the slide notes.  Run `node build_slides.js`, then open in PowerPoint.
 */

const pptxgen = require("pptxgenjs");
const pres = new pptxgen();

pres.layout = "LAYOUT_16x9";   // 10.0" x 5.625"
pres.title  = "Anomaly Detection for Time Series Data";
pres.author = "Team 13 — Digital Technology and Management";
pres.company = "Hochschule Albstadt-Sigmaringen";

// ---------------------------------------------------------------- palette
const C = {
    navy:      "0F1E3D",
    slate:     "4A6FA5",
    bgLight:   "F4F4F8",
    cardWhite: "FFFFFF",
    textDark:  "1A1A2E",
    textMuted: "64748B",
    textOnDark:"E2E8F0",
    rule:      "D7DBE0",
    coral:     "E76F51",   // semantic: "anomaly"
    teal:      "2A9D8F",   // semantic: "normal"
    amber:     "E9C46A",
};

const FONT = "Calibri";

// ---------------------------------------------------------------- helpers

/** Speaker + progress badge top-right. */
function badge(slide, speaker, n, total, onDark = false) {
    slide.addText(
        `${speaker}   ·   ${n} / ${total}`,
        {
            x: 6.5, y: 0.18, w: 3.3, h: 0.3, margin: 0,
            fontSize: 10, fontFace: FONT,
            color: onDark ? C.textOnDark : C.textMuted,
            align: "right", valign: "middle",
        }
    );
}

/** Standard light-background content slide with a left-aligned title. */
function lightSlide({ title, subtitle, speaker, n, total }) {
    const s = pres.addSlide();
    s.background = { color: C.bgLight };

    s.addText(title, {
        x: 0.5, y: 0.4, w: 7.5, h: 0.7, margin: 0,
        fontSize: 30, bold: true, fontFace: FONT,
        color: C.navy, align: "left", valign: "top",
    });
    if (subtitle) {
        s.addText(subtitle, {
            x: 0.5, y: 1.1, w: 9, h: 0.4, margin: 0,
            fontSize: 14, italic: true, fontFace: FONT,
            color: C.slate, align: "left",
        });
    }
    badge(s, speaker, n, total, false);
    return s;
}

/** A card (rounded white rectangle with a top accent color and content). */
function card(slide, { x, y, w, h, accent, title, body, kicker }) {
    // body card
    slide.addShape(pres.shapes.RECTANGLE, {
        x, y, w, h,
        fill: { color: C.cardWhite },
        line: { color: C.rule, width: 0.75 },
        shadow: {
            type: "outer", color: "0F1E3D", opacity: 0.07,
            blur: 6, offset: 1, angle: 90,
        },
    });
    // colored accent header strip (inside the card, top edge)
    slide.addShape(pres.shapes.RECTANGLE, {
        x, y, w, h: 0.08,
        fill: { color: accent }, line: { color: accent, width: 0 },
    });
    if (kicker) {
        slide.addText(kicker, {
            x: x + 0.2, y: y + 0.15, w: w - 0.4, h: 0.3, margin: 0,
            fontSize: 9, bold: true, fontFace: FONT,
            color: accent, charSpacing: 4, align: "left",
        });
    }
    if (title) {
        slide.addText(title, {
            x: x + 0.2, y: y + (kicker ? 0.45 : 0.2),
            w: w - 0.4, h: 0.4, margin: 0,
            fontSize: 15, bold: true, fontFace: FONT,
            color: C.textDark, align: "left",
        });
    }
    if (body) {
        slide.addText(body, {
            x: x + 0.2, y: y + (kicker ? 0.9 : 0.65),
            w: w - 0.4, h: h - (kicker ? 1.05 : 0.8), margin: 0,
            fontSize: 12, fontFace: FONT,
            color: C.textDark, align: "left", valign: "top",
            paraSpaceAfter: 4,
        });
    }
}

// ---------------------------------------------------------------- SLIDE 1 — title

(function buildTitle() {
    const s = pres.addSlide();
    s.background = { color: C.navy };

    // subtle abstract waveform across the bottom (drawn with shapes)
    const baseY = 4.7, ampNormal = 0.10, ampAnomaly = 0.45;
    const points = 40;
    let prevX = 0, prevY = baseY;
    for (let i = 1; i <= points; i++) {
        const x = (i / points) * 10;
        // mostly small ripples, one big spike at ~70%
        const isAnomaly = i === Math.floor(points * 0.7);
        const y = baseY - (isAnomaly ? ampAnomaly
                                     : ampNormal * Math.sin(i * 1.3));
        s.addShape(pres.shapes.LINE, {
            x: prevX, y: prevY, w: x - prevX, h: y - prevY,
            line: {
                color: isAnomaly ? C.coral : C.slate,
                width: isAnomaly ? 2.4 : 1.4,
            },
        });
        prevX = x; prevY = y;
    }

    s.addText("Anomaly Detection", {
        x: 0.5, y: 1.4, w: 9, h: 0.9, margin: 0,
        fontSize: 48, bold: true, fontFace: FONT,
        color: C.cardWhite, align: "left",
    });
    s.addText("for Time Series Data", {
        x: 0.5, y: 2.2, w: 9, h: 0.7, margin: 0,
        fontSize: 36, fontFace: FONT, color: C.textOnDark, align: "left",
    });
    s.addText("Team 13   ·   Digital Technology and Management", {
        x: 0.5, y: 3.2, w: 9, h: 0.4, margin: 0,
        fontSize: 16, fontFace: FONT, color: C.amber, align: "left",
    });
    s.addText("Simelia Salvo   ·   Mubashar Khan   ·   Harun Kazija   ·   Rayhanul Kabir", {
        x: 0.5, y: 3.7, w: 9, h: 0.35, margin: 0,
        fontSize: 13, fontFace: FONT, color: C.textOnDark, align: "left",
    });
    s.addText("Hochschule Albstadt-Sigmaringen   ·   Summer Semester 2026", {
        x: 0.5, y: 4.05, w: 9, h: 0.3, margin: 0,
        fontSize: 11, fontFace: FONT, color: C.textMuted, align: "left",
    });

    s.addNotes(
        "Good morning. Our team's topic is anomaly detection for time series data. " +
        "We will walk you through the problem, the four main families of methods used today, " +
        "and our team verdict on which directions look most promising. " +
        "I am [speaker 1] — I will start with the problem framing and the classical baselines."
    );
})();

// ============================================================ SECTION 1 — Simelia

/** Dark section-opener slide. Doubles as Simelia's slide 1/5. */
function sectionOpener({ num, title, speaker, lead, n, total }) {
    const s = pres.addSlide();
    s.background = { color: C.navy };

    // big number block on the left
    s.addShape(pres.shapes.RECTANGLE, {
        x: 0.7, y: 1.7, w: 2.6, h: 2.6,
        fill: { color: C.navy },
        line: { color: C.amber, width: 2 },
    });
    s.addText(num, {
        x: 0.7, y: 1.7, w: 2.6, h: 2.6, margin: 0,
        fontSize: 110, bold: true, fontFace: FONT,
        color: C.amber, align: "center", valign: "middle",
    });

    s.addText("SECTION", {
        x: 4.1, y: 1.7, w: 5.5, h: 0.3, margin: 0,
        fontSize: 11, bold: true, charSpacing: 8,
        fontFace: FONT, color: C.amber, align: "left",
    });
    s.addText(title, {
        x: 4.1, y: 2.05, w: 5.5, h: 1.0, margin: 0,
        fontSize: 26, bold: true, fontFace: FONT,
        color: C.cardWhite, align: "left",
    });
    s.addText(lead, {
        x: 4.1, y: 3.15, w: 5.5, h: 1.0, margin: 0,
        fontSize: 14, fontFace: FONT, italic: true,
        color: C.textOnDark, align: "left",
    });
    s.addText("Presented by " + speaker, {
        x: 4.1, y: 4.4, w: 5.5, h: 0.3, margin: 0,
        fontSize: 11, fontFace: FONT, charSpacing: 4,
        color: C.amber, align: "left",
    });
    badge(s, speaker, n, total, true);
    return s;
}

// ---------- Slide 2 (Simelia 1/5) ---------------------------------- opener
{
    const s = sectionOpener({
        num: "01",
        title: "Foundations & Classical Baselines",
        speaker: "Simelia Salvo",
        lead: "What is a time-series anomaly, why is it hard, and how was it handled before deep learning?",
        n: 1, total: 5,
    });
    s.addNotes(
        "I'll spend my five minutes setting the scene. First: what we actually mean by " +
        "an anomaly in a time series, and why this matters in industry, finance and " +
        "healthcare. Then the three types of anomalies the literature distinguishes. " +
        "Then four reasons the problem is structurally hard. And finally the classical " +
        "baselines that are still deployed today — because we cannot fairly judge deep " +
        "learning without knowing what it has to beat."
    );
}

// ---------- Slide 3 (Simelia 2/5) -- definition + stakes ---------------------
{
    const s = lightSlide({
        title: "What is a time-series anomaly?",
        subtitle: "An observation — or a sub-sequence — whose behaviour breaks the expected pattern.",
        speaker: "Simelia Salvo", n: 2, total: 5,
    });
    // left text
    s.addText(
        "Anomalies matter not because they are unusual numbers, but because they " +
        "correlate with real-world events that need a response.",
        {
            x: 0.5, y: 1.7, w: 4.2, h: 1.8, margin: 0,
            fontSize: 14, fontFace: FONT, color: C.textDark,
            align: "left", valign: "top", paraSpaceAfter: 6,
        }
    );
    s.addText(
        [
            { text: "Bearing failure", options: { bold: true, color: C.navy, breakLine: true } },
            { text: "in a wind turbine", options: { color: C.textMuted, breakLine: true } },
            { text: " ", options: { breakLine: true } },
            { text: "Fraudulent transaction", options: { bold: true, color: C.navy, breakLine: true } },
            { text: "in a payment network", options: { color: C.textMuted, breakLine: true } },
            { text: " ", options: { breakLine: true } },
            { text: "Arrhythmia", options: { bold: true, color: C.navy, breakLine: true } },
            { text: "in an ECG trace", options: { color: C.textMuted, breakLine: true } },
            { text: " ", options: { breakLine: true } },
            { text: "Intrusion", options: { bold: true, color: C.navy, breakLine: true } },
            { text: "in network traffic", options: { color: C.textMuted } },
        ],
        {
            x: 5.0, y: 1.6, w: 4.5, h: 3.5, margin: 0,
            fontSize: 13, fontFace: FONT, align: "left", valign: "top",
        }
    );
    s.addNotes(
        "A time series is just an ordered sequence of measurements. An anomaly is an " +
        "observation whose behaviour deviates significantly from what the past would " +
        "lead us to expect. The reason we care is that these deviations correlate with " +
        "real-world events that demand attention — a bearing failure in a turbine, a " +
        "fraudulent transaction, an arrhythmia, a network intrusion. The numbers above " +
        "are real: unplanned downtime in process industries runs into tens of thousands " +
        "of euros per hour, and global card-fraud losses are in the tens of billions of " +
        "dollars per year. Different domains, same underlying task."
    );
}

// ---------- Slide 4 (Simelia 3/5) -- three types --------------------------
{
    const s = lightSlide({
        title: "Three types of anomalies",
        subtitle: "The distinction matters: it changes which method is appropriate.",
        speaker: "Simelia Salvo", n: 3, total: 5,
    });
    card(s, {
        x: 0.5, y: 1.7, w: 3.0, h: 3.4, accent: C.coral,
        kicker: "POINT",
        title: "Single rogue value",
        body: "One observation deviates sharply, e.g. a sudden temperature spike. Easiest to detect.",
    });
    card(s, {
        x: 3.6, y: 1.7, w: 3.0, h: 3.4, accent: C.amber,
        kicker: "CONTEXTUAL",
        title: "Normal value, wrong context",
        body: "90% CPU is normal during a batch job, anomalous at 3 a.m. on a weekend. Context — time, mode, season — defines normality.",
    });
    card(s, {
        x: 6.7, y: 1.7, w: 3.0, h: 3.4, accent: C.teal,
        kicker: "COLLECTIVE",
        title: "Anomalous sub-sequence",
        body: "Individually normal values that together form an unusual pattern: a slow drift, a missing oscillation, a rare combination of channels.",
    });
    s.addNotes(
        "Three families. Point anomalies are the textbook case — a single rogue value, " +
        "easy to find. Contextual anomalies are where things get interesting in practice: " +
        "a value that is perfectly normal in absolute terms but unusual given the context " +
        "— the time of day, the operating mode, the season. The 90 percent CPU example " +
        "is concrete: fine during a batch job, an alarm at 3 a.m. on a Sunday. Collective " +
        "anomalies are the hardest — every individual value looks normal, but the pattern " +
        "of the sub-sequence is anomalous. Detecting these usually needs a model that " +
        "explicitly captures temporal structure, which is exactly where deep learning " +
        "starts to pay off."
    );
}

// ---------- Slide 5 (Simelia 4/5) -- why it's hard ------------------------
{
    const s = lightSlide({
        title: "Why is this problem structurally hard?",
        subtitle: "Four difficulties recur across almost every real application.",
        speaker: "Simelia Salvo", n: 4, total: 5,
    });
    const cards = [
        { x: 0.5, y: 1.7, accent: C.coral, kicker: "LABELS",
          title: "Scarce and expensive",
          body: "Real anomalies are rare; ground-truth labels are costly. Most data is unlabelled — unsupervised methods dominate." },
        { x: 5.05, y: 1.7, accent: C.coral, kicker: "IMBALANCE",
          title: "<1% positive class",
          body: "Standard accuracy is useless. Precision, recall, F1 and ROC-AUC become the relevant metrics." },
        { x: 0.5, y: 3.45, accent: C.coral, kicker: "DRIFT",
          title: "Normal changes over time",
          body: "Equipment ages, user behaviour shifts, seasons cycle. A model trained today may be stale in months." },
        { x: 5.05, y: 3.45, accent: C.coral, kicker: "MULTIVARIATE",
          title: "Hundreds of channels",
          body: "Industrial signals are correlated. Anomalies often live in the relationship between sensors, not in any single one." },
    ];
    for (const c of cards) {
        card(s, { ...c, w: 4.45, h: 1.65 });
    }
    s.addNotes(
        "Four recurring difficulties. First, label scarcity: real anomalies are rare and " +
        "expensive to confirm, which is why most of the literature is unsupervised or " +
        "semi-supervised. Second, severe class imbalance — anomalies are typically well " +
        "under one percent of samples, so raw accuracy is meaningless and we have to " +
        "rely on precision, recall, F1, ROC-AUC. Third, concept drift: the definition of " +
        "normal keeps moving — equipment ages, user behaviour evolves, seasons cycle. A " +
        "model that is excellent today can be useless in six months. And fourth, " +
        "multivariate dependencies: industrial systems expose hundreds of correlated " +
        "channels, and the anomaly can be invisible in any single channel but obvious " +
        "in the relationships between them. This last point is what motivates the graph " +
        "models Rayhanul will cover at the end."
    );
}

// ---------- Slide 6 (Simelia 5/5) -- classical baselines --------------------
{
    const s = lightSlide({
        title: "Classical baselines still matter",
        subtitle: "Fast, interpretable, deployed — and the bar deep learning has to clear.",
        speaker: "Simelia Salvo", n: 5, total: 5,
    });
    card(s, {
        x: 0.5, y: 1.7, w: 4.4, h: 3.4, accent: C.slate,
        kicker: "STATISTICAL",
        title: "Forecast the next value, watch the residual",
        body: "3σ thresholds on rolling means · IQR cut-offs · ARIMA forecasts · Holt-Winters for seasonal series.\n\nDecades of theory, fully interpretable. Break on high-dimensional, non-linear or non-stationary signals.",
    });
    card(s, {
        x: 5.1, y: 1.7, w: 4.4, h: 3.4, accent: C.slate,
        kicker: "DISTANCE / DENSITY",
        title: "Isolate or compare against neighbours",
        body: "Isolation Forest (Liu 2008) — the de-facto industry baseline.\nLocal Outlier Factor (LOF) · One-Class SVM.\n\nApplied on sliding-window features; fast to train, weak when features are hard to engineer.",
    });
    s.addNotes(
        "Before we get to deep learning we have to acknowledge the classical baselines, " +
        "because they are still in production. On the statistical side: a rolling-mean " +
        "three-sigma rule will catch a lot of point anomalies for free. ARIMA generalises " +
        "this by modelling the temporal dependence explicitly — generate a forecast, watch " +
        "the residual. Holt-Winters handles seasonal effects similarly. These methods are " +
        "cheap, fully interpretable, but they assume relatively stable, low-dimensional, " +
        "roughly linear dynamics. On the distance side, Isolation Forest from 2008 is " +
        "still the industry baseline you have to beat — it scales linearly in samples. " +
        "LOF and One-Class SVM are used on sliding-window features. The honest summary " +
        "is that classical methods are still strong when the data is low-dimensional and " +
        "the dynamics are stable. That is exactly where they stop working — and where " +
        "deep learning takes over. So with that, I hand over to Mubashar."
    );
}

// ============================================================ SECTION 2 — Mubashar

// ---------- Slide 7 (Mubashar 1/5) -------------------------------- opener
{
    const s = sectionOpener({
        num: "02",
        title: "Reconstruction & Forecasting DL",
        speaker: "Mubashar Khan",
        lead: "Train on normal data; flag what the model can't reconstruct or predict — still the most deployed DL approach.",
        n: 1, total: 5,
    });
    s.addNotes(
        "Thanks Simelia. My five minutes cover the first generation of deep-learning " +
        "detectors — the ones built on the simple idea: learn what normal looks like, " +
        "then flag anything you can't explain. I'll show you the two complementary " +
        "operationalisations of that idea, walk through LSTM forecasting and the " +
        "autoencoder family, explain how a continuous error becomes a binary alert, " +
        "and close with the open problems that motivate what Harun will cover next."
    );
}

// ---------- Slide 8 (Mubashar 2/5) -- two ideas --------------------------
{
    const s = lightSlide({
        title: "Two complementary ideas",
        subtitle: "Both train only on normal data, both score the error at inference time.",
        speaker: "Mubashar Khan", n: 2, total: 5,
    });

    // helper: draw a labelled block
    const block = (x, y, w, h, label, color) => {
        s.addShape(pres.shapes.RECTANGLE, {
            x, y, w, h,
            fill: { color: C.cardWhite },
            line: { color, width: 1.25 },
        });
        s.addText(label, {
            x, y, w, h, margin: 0,
            fontSize: 11, bold: true, fontFace: FONT,
            color: C.textDark, align: "center", valign: "middle",
        });
    };
    const arrow = (x1, x2, y) => {
        s.addShape(pres.shapes.LINE, {
            x: x1, y, w: x2 - x1, h: 0,
            line: { color: C.textMuted, width: 1.5, endArrowType: "triangle" },
        });
    };

    // --- Reconstruction pipeline (top half) ---
    s.addText("RECONSTRUCTION", {
        x: 0.5, y: 1.7, w: 9, h: 0.3, margin: 0,
        fontSize: 11, bold: true, charSpacing: 6, fontFace: FONT,
        color: C.teal, align: "left",
    });
    block(0.5, 2.1, 1.6, 0.7, "Input window", C.slate);
    arrow(2.15, 2.85, 2.45);
    block(2.85, 2.1, 1.4, 0.7, "Encoder", C.slate);
    arrow(4.3, 4.5, 2.45);
    block(4.5, 2.25, 0.7, 0.4, "z", C.coral);
    arrow(5.25, 5.45, 2.45);
    block(5.45, 2.1, 1.4, 0.7, "Decoder", C.slate);
    arrow(6.9, 7.1, 2.45);
    block(7.1, 2.1, 1.6, 0.7, "Reconstruction", C.slate);
    s.addText("→  high reconstruction error  =  anomaly", {
        x: 0.5, y: 2.85, w: 9, h: 0.3, margin: 0,
        fontSize: 11, italic: true, fontFace: FONT,
        color: C.textMuted, align: "right",
    });

    // --- Forecasting pipeline (bottom half) ---
    s.addText("FORECASTING", {
        x: 0.5, y: 3.45, w: 9, h: 0.3, margin: 0,
        fontSize: 11, bold: true, charSpacing: 6, fontFace: FONT,
        color: C.coral, align: "left",
    });
    block(0.5, 3.85, 1.9, 0.7, "Past window", C.slate);
    arrow(2.45, 2.85, 4.2);
    block(2.85, 3.85, 1.9, 0.7, "Forecast model", C.slate);
    arrow(4.8, 5.2, 4.2);
    block(5.2, 3.85, 1.9, 0.7, "Predicted next step", C.slate);
    arrow(7.15, 7.55, 4.2);
    block(7.55, 3.85, 1.8, 0.7, "Compare to truth", C.slate);
    s.addText("→  high prediction error  =  anomaly", {
        x: 0.5, y: 4.6, w: 9, h: 0.3, margin: 0,
        fontSize: 11, italic: true, fontFace: FONT,
        color: C.textMuted, align: "right",
    });

    s.addNotes(
        "Both families rest on the same idea: train only on normal data, score the error " +
        "at inference time. They differ in what the network is asked to do. " +
        "Reconstruction-based methods compress an input window into a low-dimensional " +
        "latent z, then try to reconstruct the window. A model trained only on normal " +
        "data reconstructs anomalies badly — the reconstruction error becomes the score. " +
        "Forecasting methods instead predict the next value from the past, and use the " +
        "prediction error as the score. Both are trained with standard regression " +
        "objectives — mean squared error or its probabilistic equivalent — but used at " +
        "inference time as unsupervised detectors. This is elegant: we never have to " +
        "label any anomalies. We just have to trust that our training data is mostly " +
        "normal, which is usually true in practice."
    );
}

// ---------- Slide 9 (Mubashar 3/5) -- LSTM / GRU forecasting ----------------
{
    const s = lightSlide({
        title: "Forecasting with LSTM / GRU",
        subtitle: "Recurrent cells maintain a hidden state along the sequence — natural fit for time series.",
        speaker: "Mubashar Khan", n: 3, total: 5,
    });
    card(s, {
        x: 0.5, y: 1.7, w: 4.4, h: 3.4, accent: C.teal,
        kicker: "FOUNDATIONAL PAPERS",
        title: "Stacked LSTMs as anomaly detectors",
        body: "Malhotra et al. 2015 — ECG, space-shuttle, engine data. Forecast the next step, fit the error distribution on a held-out normal set, flag tail samples.\n\nHundman et al. 2018 — multivariate NASA telemetry, with non-parametric dynamic thresholding on top.",
    });
    card(s, {
        x: 5.1, y: 1.7, w: 4.4, h: 3.4, accent: C.coral,
        kicker: "STRENGTHS  /  WEAKNESSES",
        title: "Where recurrence helps and where it hurts",
        body: "+  Captures short- to medium-range temporal dependencies without feature engineering\n+  Continuous, tunable anomaly score\n\n−  Sequential training is slow\n−  Long-range dependencies fade through the hidden state\n−  Multi-step forecast errors compound",
    });
    s.addNotes(
        "Recurrent networks — LSTM and GRU cells — were the natural first choice " +
        "because they maintain an internal hidden state that evolves with the sequence. " +
        "Malhotra and colleagues in 2015 were among the first to apply stacked LSTMs " +
        "to anomaly detection: train the model to forecast the next observation, fit " +
        "the distribution of forecast errors on a held-out normal set, and flag any " +
        "new error in the tail. Hundman and team in 2018 extended this to NASA " +
        "spacecraft telemetry with a non-parametric thresholding scheme on top. The " +
        "strength of these models is that they capture temporal dependencies without " +
        "explicit feature engineering, and the score is continuous and tunable. The " +
        "weaknesses are also well known: sequential training is slow, very long-range " +
        "dependencies fade through the hidden state, and errors compound when you " +
        "forecast multiple steps ahead. Those weaknesses are exactly what Harun's " +
        "transformer section addresses."
    );
}

// ---------- Slide 10 (Mubashar 4/5) -- autoencoders ----------------------
{
    const s = lightSlide({
        title: "Reconstruction with autoencoders",
        subtitle: "Encoder → narrow bottleneck → decoder. The bottleneck forces the model to learn what 'normal' is.",
        speaker: "Mubashar Khan", n: 4, total: 5,
    });
    const cards = [
        { kicker: "DENSE AE", title: "Fully-connected",
          body: "Simplest baseline. Treats the window as a flat vector. Cheap and surprisingly competitive." },
        { kicker: "CONV AE", title: "1D convolutions",
          body: "Best when patterns are local and translation-invariant — vibration signals, high-frequency sensors." },
        { kicker: "LSTM AE", title: "Recurrent encoder/decoder",
          body: "EncDec-AD (Malhotra 2016): combines temporal modelling with the reconstruction principle." },
        { kicker: "VAE", title: "Probabilistic latent",
          body: "OmniAnomaly (Su 2019): stochastic recurrent VAE, principled log-likelihood score, robust to noise." },
    ];
    let i = 0;
    for (const c of cards) {
        const col = i % 2, row = Math.floor(i / 2);
        card(s, {
            x: 0.5 + col * 4.55, y: 1.7 + row * 1.75,
            w: 4.45, h: 1.65, accent: C.teal, ...c,
        });
        i++;
    }
    s.addNotes(
        "An autoencoder maps the input through a narrow bottleneck and tries to " +
        "reconstruct it. When the bottleneck is narrow enough, the network has to " +
        "learn a compressed representation of what normal data looks like — and it " +
        "cannot faithfully reconstruct patterns it has never seen. " +
        "Four flavours are worth knowing. Dense AE — fully-connected, the simplest, " +
        "treats the window as a flat vector. Conv AE — uses 1D convolutions; best when " +
        "patterns are local and translation-invariant, which is typical for vibration " +
        "data. LSTM AE — combines temporal modelling with the reconstruction principle, " +
        "the EncDec-AD architecture from Malhotra 2016. And VAE — the probabilistic " +
        "version: the encoder outputs the parameters of a distribution rather than a " +
        "deterministic vector, which gives a principled log-likelihood as the anomaly " +
        "score. OmniAnomaly from Su 2019 is a stochastic recurrent VAE for multivariate " +
        "sensor data and is one of the most-cited references in the field."
    );
}

// ---------- Slide 11 (Mubashar 5/5) -- thresholding + bridge ----------------
{
    const s = lightSlide({
        title: "From error to alert",
        subtitle: "Thresholding matters as much as model choice; over-generalisation is the main failure mode.",
        speaker: "Mubashar Khan", n: 5, total: 5,
    });
    card(s, {
        x: 0.5, y: 1.7, w: 2.9, h: 2.6, accent: C.amber,
        kicker: "FIXED QUANTILE",
        title: "Match a target false-alarm rate",
        body: "Pick the threshold so the held-out normal set produces, say, one alert per day.\n\nSimple, transparent.",
    });
    card(s, {
        x: 3.55, y: 1.7, w: 2.9, h: 2.6, accent: C.amber,
        kicker: "DISTRIBUTIONAL FIT",
        title: "Tail of a fitted distribution",
        body: "Fit Gaussian / log-normal / generalised Pareto to normal errors. Flag observations beyond a tail probability.",
    });
    card(s, {
        x: 6.6, y: 1.7, w: 2.9, h: 2.6, accent: C.amber,
        kicker: "DYNAMIC",
        title: "Adapt to local error stats",
        body: "SPOT / POT framework: threshold tracks local statistics of the error stream itself. Handles non-stationarity.",
    });
    s.addText(
        "Open problems that motivate the next section: over-generalisation when the bottleneck is too wide,  " +
        "noisy-but-normal signals producing fat tails, fixed-window blindness. Active research: MemAE, USAD, hybrid models.",
        {
            x: 0.5, y: 4.5, w: 9, h: 0.85, margin: 0,
            fontSize: 11, italic: true, fontFace: FONT,
            color: C.textMuted, align: "left", valign: "top",
        }
    );
    s.addNotes(
        "Both families output a continuous error, not a binary decision — so the " +
        "thresholding step matters. Three common approaches. Fixed quantile: pick the " +
        "threshold so the held-out normal set produces a target false-alarm rate, say " +
        "one alert per day. Distributional fit: fit a Gaussian, log-normal or " +
        "generalised Pareto to the normal errors and flag observations beyond a tail " +
        "probability — more principled. And dynamic thresholding, like the SPOT/POT " +
        "framework, which adapts the threshold to local statistics of the error stream " +
        "itself — that is what you need under non-stationarity. " +
        "In real deployments the choice of thresholding scheme matters as much for " +
        "downstream performance as the choice of model architecture. " +
        "Open problems: over-generalisation when the bottleneck is too wide, noisy-but-" +
        "normal signals producing fat-tailed errors, and fixed-window blindness. " +
        "Active research includes memory-augmented autoencoders, adversarial training " +
        "with USAD, and hybrid reconstruction-plus-forecasting models. With that, over " +
        "to Harun for the transformer family."
    );
}

// ============================================================ SECTION 3 — Harun

// ---------- Slide 12 (Harun 1/5) -- opener -------------------------------
{
    const s = sectionOpener({
        num: "03",
        title: "Transformer-Based Methods",
        speaker: "Harun Kazija",
        lead: "Replace recurrence with attention: parallel training, direct long-range links, interpretable maps.",
        n: 1, total: 5,
    });
    s.addNotes(
        "Thanks Mubashar. In my five minutes I'll cover why the field moved from " +
        "recurrence to attention, and then walk you through the three architectures " +
        "that defined the transformer wave in time-series anomaly detection: Anomaly " +
        "Transformer, TranAD, and TimesNet. I'll close with a sobering finding from a " +
        "recent critical benchmark."
    );
}

// ---------- Slide 13 (Harun 2/5) -- why attention -------------------------
{
    const s = lightSlide({
        title: "Why attention beats recurrence here",
        subtitle: "Recurrence compresses the past into a state; attention lets every step see every other step directly.",
        speaker: "Harun Kazija", n: 2, total: 5,
    });
    card(s, {
        x: 0.5, y: 1.7, w: 4.4, h: 3.4, accent: C.coral,
        kicker: "RECURRENT (RNN / LSTM)",
        title: "Two structural limitations",
        body: "Cannot be parallelised across the time axis — training is slow.\n\nLong-range dependencies are diluted as information passes through many hidden states.",
    });
    card(s, {
        x: 5.1, y: 1.7, w: 4.4, h: 3.4, accent: C.teal,
        kicker: "TRANSFORMER (VASWANI 2017)",
        title: "Self-attention solves both",
        body: "Every position attends directly to every other position, weighted by learned scores.\n\nFully parallel in training. Direct long-range dependencies. Attention map is interpretable.",
    });
    s.addNotes(
        "Recurrent networks process the sequence step by step and compress the whole " +
        "past into a single hidden state. That has two structural limitations: training " +
        "cannot be parallelised across the time axis, which makes it slow; and " +
        "information from distant time steps gets diluted by the time it reaches the " +
        "present. The transformer, introduced by Vaswani and colleagues in 2017, " +
        "replaces recurrence with self-attention — every position attends directly to " +
        "every other position, weighted by learned scores. That solves both problems " +
        "at once, and gives a bonus: the attention map itself is interpretable, which " +
        "matters when you need to explain why an alarm was raised."
    );
}

// ---------- Slide 14 (Harun 3/5) -- Anomaly Transformer -------------------
{
    const s = lightSlide({
        title: "Anomaly Transformer  (ICLR 2022)",
        subtitle: "Xu et al. — the first dedicated transformer for time-series anomaly detection.",
        speaker: "Harun Kazija", n: 3, total: 5,
    });
    card(s, {
        x: 0.5, y: 1.7, w: 9.0, h: 1.5, accent: C.slate,
        kicker: "KEY IDEA  ·  ASSOCIATION DISCREPANCY",
        title: "Two views of every time point",
        body: "Prior association: a learned Gaussian-like attention restricted to nearby steps.    Series association: full self-attention over the whole window.",
    });
    card(s, {
        x: 0.5, y: 3.3, w: 4.4, h: 1.9, accent: C.teal,
        kicker: "NORMAL POINTS",
        title: "Similar prior and series",
        body: "Their context is dominated by their local neighbourhood — the two views agree.",
    });
    card(s, {
        x: 5.1, y: 3.3, w: 4.4, h: 1.9, accent: C.coral,
        kicker: "ANOMALIES",
        title: "Discrepancy emerges",
        body: "Non-trivial dependencies on distant points → the two views diverge. Discrepancy + reconstruction error = anomaly score. Strong on MSL, SMAP, SMD, SWaT.",
    });
    s.addNotes(
        "Anomaly Transformer was the first dedicated transformer design for this task. " +
        "Its key idea is the association discrepancy. For each time point, the model " +
        "computes two views. A prior association — a learned Gaussian-like attention " +
        "restricted to nearby steps. And a series association — the standard " +
        "self-attention over the whole window. Normal points tend to have similar " +
        "prior and series associations, because their context is dominated by their " +
        "local neighbourhood. Anomalous points show a clear discrepancy, because they " +
        "have non-trivial dependencies with distant points. The discrepancy itself, " +
        "combined with the reconstruction error, becomes the anomaly score. The model " +
        "reported strong results on the standard benchmarks — MSL, SMAP, SMD, SWaT."
    );
}

// ---------- Slide 15 (Harun 4/5) -- TranAD ---------------------------------
{
    const s = lightSlide({
        title: "TranAD  (VLDB 2022)",
        subtitle: "Tuli et al. — built for the production constraints: high volume, fast inference, scarce training data.",
        speaker: "Harun Kazija", n: 4, total: 5,
    });
    card(s, {
        x: 0.5, y: 1.7, w: 4.4, h: 3.4, accent: C.slate,
        kicker: "ARCHITECTURE",
        title: "Encoder–decoder + adversarial loss",
        body: "Transformer encoder-decoder backbone.\n\nAdversarial training amplifies the reconstruction error around anomalies.\n\nTwo-phase decoder: first produce a focus score, then refine the reconstruction.",
    });
    card(s, {
        x: 5.1, y: 1.7, w: 4.4, h: 3.4, accent: C.teal,
        kicker: "WHY IT MATTERS",
        title: "Production-grade trade-off",
        body: "Competitive accuracy with a fraction of the training time of earlier deep models.\n\nThat is the kind of trade-off that decides whether a research model ever reaches a real factory floor.",
    });
    s.addNotes(
        "TranAD targets the practical constraints of large-scale multivariate " +
        "monitoring: high data volume, the need for fast inference, and limited " +
        "training data. It combines a transformer encoder-decoder with an adversarial " +
        "training scheme that amplifies the reconstruction error around anomalies. The " +
        "decoder works in two phases: it first produces a focus score, then refines " +
        "the reconstruction. The headline result is competitive accuracy with a " +
        "fraction of the training time of earlier deep models — and that is exactly " +
        "the kind of trade-off that decides whether a research model ever reaches a " +
        "real factory floor."
    );
}

// ---------- Slide 16 (Harun 5/5) -- TimesNet + honest critique --------------
{
    const s = lightSlide({
        title: "TimesNet  ·  ICLR 2023",
        subtitle: "Reshape via FFT into a 2-D tensor of intra- and inter-period variation, then use 2-D convolutions — and an honest caveat.",
        speaker: "Harun Kazija", n: 5, total: 5,
    });
    card(s, {
        x: 0.5, y: 1.7, w: 4.4, h: 3.4, accent: C.teal,
        kicker: "TIMESNET",
        title: "Multi-scale modelling by design",
        body: "FFT identifies the dominant periodicities. Reshape into a 2-D tensor — one axis intra-period, one inter-period. 2-D convolution blocks then process it.\n\nGeneral-purpose: forecasting, classification, imputation, anomaly detection. Near top of public benchmarks.",
    });
    card(s, {
        x: 5.1, y: 1.7, w: 4.4, h: 3.4, accent: C.coral,
        kicker: "OPEN CHALLENGES",
        title: "Cost, scale, and the Kim 2022 reality check",
        body: "Self-attention scales quadratically with sequence length → expensive on long industrial histories.\n\nLarge parameter counts → awkward on edge devices or under frequent retraining.\n\nKim et al. 2022: carefully-tuned simple baselines match or beat transformer detectors on several public datasets. Architectural novelty is not enough on its own.",
    });
    s.addNotes(
        "TimesNet takes a different angle. Rather than treating the series as a " +
        "one-dimensional sequence, it identifies the dominant periodicities via FFT " +
        "and reshapes the series into a 2-D tensor — one axis is intra-period " +
        "variation, the other is inter-period variation. Standard 2-D convolution " +
        "blocks then process this tensor. The model is general enough to be applied " +
        "to forecasting, classification, imputation and anomaly detection, and it " +
        "currently sits at or near the top of several public benchmarks. " +
        "Its appeal is that it explicitly models multiple time scales at once, which " +
        "is exactly where window-based reconstruction models tend to fail. " +
        "On the right is the honest caveat I owe you. Self-attention scales " +
        "quadratically with sequence length, so transformers are expensive on the long " +
        "histories that industrial monitoring produces. Parameter counts are high, " +
        "which is awkward when you have to deploy on edge devices or retrain " +
        "frequently. And the critical study by Kim and colleagues in 2022 showed that " +
        "simple baselines, when carefully tuned, can match or beat transformer-based " +
        "detectors on several public datasets — a reminder that architectural novelty " +
        "alone does not guarantee real-world gains. Over to Rayhanul."
    );
}

// ============================================================ SECTION 4 — Rayhanul

// ---------- Slide 17 (Rayhanul 1/5) -- opener -----------------------------
{
    const s = sectionOpener({
        num: "04",
        title: "Graphs, SSL & Team Verdict",
        speaker: "Rayhanul Kabir",
        lead: "Model relationships between sensors. Learn without labels. Then commit to a verdict.",
        n: 1, total: 5,
    });
    s.addNotes(
        "Thanks Harun. My five minutes close the survey. I'll explain why industrial " +
        "monitoring is fundamentally a graph problem; introduce the two main graph " +
        "models, GDN and MTAD-GAT; cover self-supervised and contrastive learning and " +
        "the foundation-model trajectory; flag the four open challenges the field has " +
        "yet to solve; and finish with our team verdict on which directions look most " +
        "promising."
    );
}

// ---------- Slide 18 (Rayhanul 2/5) -- graphs + GDN/MTAD-GAT ---------------
{
    const s = lightSlide({
        title: "Why graphs?  Why GDN and MTAD-GAT?",
        subtitle: "Each sensor is a node; relationships between sensors are edges; the model propagates information along them.",
        speaker: "Rayhanul Kabir", n: 2, total: 5,
    });
    card(s, {
        x: 0.5, y: 1.7, w: 4.4, h: 3.4, accent: C.teal,
        kicker: "GDN  ·  AAAI 2021",
        title: "Graph Deviation Network",
        body: "Sensor embeddings → top-k similar embeddings become neighbours → graph-attention layer predicts each sensor from its neighbours.\n\nDeviation between prediction and observation = anomaly score.\n\nLearned graph is interpretable — supports root-cause analysis.",
    });
    card(s, {
        x: 5.1, y: 1.7, w: 4.4, h: 3.4, accent: C.teal,
        kicker: "MTAD-GAT  ·  ICDM 2020",
        title: "Two graph-attention modules in parallel",
        body: "One graph over the time dimension.\nOne graph over the feature dimension.\n\nFused in a joint forecasting-plus-reconstruction objective — captures both temporal patterns within sensors and cross-sensor relationships.",
    });
    s.addNotes(
        "Industrial systems rarely consist of a single sensor. A wind farm exposes " +
        "thousands of correlated channels; a server fleet emits hundreds of metrics " +
        "per machine; a water-treatment plant has dozens of pumps, valves and tanks " +
        "co-evolving. Purely temporal models leave the relationships between channels " +
        "on the table. Graph-based methods make that structure explicit. " +
        "GDN — the Graph Deviation Network from AAAI 2021 — learns the graph " +
        "automatically: each sensor is represented by an embedding, the top-k most " +
        "similar embeddings define its neighbours, and a graph-attention layer " +
        "predicts each sensor from its neighbours. The deviation between prediction " +
        "and observation is the anomaly score. Crucially the learned graph is " +
        "interpretable — when an alarm fires, you can inspect the strongest neighbours " +
        "to localise the root cause. " +
        "MTAD-GAT, from ICDM 2020, runs two graph-attention modules in parallel — one " +
        "over the time dimension, one over the feature dimension — and fuses them in " +
        "a joint forecasting-plus-reconstruction objective. That dual view captures " +
        "both within-sensor temporal patterns and cross-sensor relationships at each " +
        "time step."
    );
}

// ---------- Slide 19 (Rayhanul 3/5) -- self-supervised -------------------
{
    const s = lightSlide({
        title: "Self-supervised learning",
        subtitle: "Learn general-purpose representations from unlabelled time series — then specialise cheaply. And the foundation-model question.",
        speaker: "Rayhanul Kabir", n: 3, total: 5,
    });
    card(s, {
        x: 0.5, y: 1.7, w: 4.4, h: 3.4, accent: C.slate,
        kicker: "TS2VEC  ·  AAAI 2022",
        title: "Hierarchical contrastive learning",
        body: "Positives: overlapping sub-sequences of the same series.\nNegatives: different series.\n\nTrain the network to bring positives close and push negatives apart. Resulting embeddings transfer to forecasting, classification, anomaly detection.",
    });
    card(s, {
        x: 5.1, y: 1.7, w: 4.4, h: 3.4, accent: C.slate,
        kicker: "WHERE THIS IS HEADING",
        title: "Foundation models for time series",
        body: "CoST, TS-TCC, SimMTM — masked modelling and decomposition objectives.\n\nTimesFM, Chronos — large pretrained encoders trained on vast unlabelled corpora.\n\nPromise: one model, many downstream tasks, minimal labelled data.",
    });
    s.addNotes(
        "A more recent trend tries to remove the dependence on hand-designed " +
        "reconstruction or forecasting objectives by learning general-purpose " +
        "representations of time series in a self-supervised way. TS2Vec from AAAI " +
        "2022 proposes a hierarchical contrastive framework: positive pairs are " +
        "formed from overlapping sub-sequences of the same series, negative pairs " +
        "from different series, and the network is trained to bring positives close " +
        "in embedding space and push negatives apart. The resulting representations " +
        "transfer well to forecasting, classification and anomaly detection without " +
        "any task-specific architecture. " +
        "Follow-ups like CoST, TS-TCC and SimMTM explore other self-supervised " +
        "objectives — masked modelling, decomposition into trend and seasonality. " +
        "And the field is starting to build large pretrained time-series models, " +
        "like TimesFM and Chronos. The promise is the same as in language and " +
        "vision: a single pretrained encoder that can be specialised cheaply to many " +
        "downstream tasks with little labelled data. Whether this will dominate the " +
        "way it dominates language tasks is still an open question."
    );
}

// ---------- Slide 20 (Rayhanul 4/5) -- cross-cutting challenges ---------
{
    const s = lightSlide({
        title: "Four cross-cutting open challenges",
        subtitle: "Independent of the architecture family, the field has yet to fully solve these.",
        speaker: "Rayhanul Kabir", n: 4, total: 5,
    });
    const items = [
        { kicker: "EVALUATION", title: "Move past point-adjustment",
          body: "Widely-used point-adjustment metric inflates F1. Range-based F1 and affiliation metrics are gaining ground." },
        { kicker: "CONCEPT DRIFT", title: "Continual / online adaptation",
          body: "Most models evaluated in static train/test splits. Production needs online updates rarely tested in academia." },
        { kicker: "EXPLAINABILITY", title: "Tell me which sensor, which window",
          body: "An alarm without a reason is operationally useless. Industry increasingly demands traceable explanations." },
        { kicker: "FOUNDATION MODELS", title: "Will pretrained encoders dominate?",
          body: "Following NLP and vision, large pretrained time-series models are arriving. Open question whether they will rule anomaly detection." },
    ];
    let i = 0;
    for (const it of items) {
        const col = i % 2, row = Math.floor(i / 2);
        card(s, {
            x: 0.5 + col * 4.55, y: 1.7 + row * 1.75,
            w: 4.45, h: 1.65, accent: C.amber, ...it,
        });
        i++;
    }
    s.addNotes(
        "Four challenges that recur regardless of which architecture family you pick. " +
        "First, evaluation. The widely-used point-adjustment metric inflates F1 scores " +
        "and obscures real differences — the community is moving towards stricter " +
        "metrics like range-based F1 and affiliation precision/recall. " +
        "Second, concept drift. Most published models are evaluated in a static " +
        "train/test setting; continual learning and online adaptation are essential " +
        "for production but rarely tested. " +
        "Third, explainability. An alarm without a reason is operationally useless. " +
        "Methods that tell you which sensor, which time window and which past event " +
        "drove the alarm are increasingly demanded by industry. " +
        "Fourth, foundation models. Following NLP and vision, the field is starting " +
        "to build large pretrained time-series models — TimesFM, Chronos. Whether " +
        "they will dominate anomaly detection in the way they dominate language " +
        "tasks is still an open question."
    );
}

// ---------- Slide 21 (Rayhanul 5/5) -- team verdict (dark) ---------------
{
    const s = pres.addSlide();
    s.background = { color: C.navy };

    s.addText("Team verdict — what looks most promising", {
        x: 0.5, y: 0.4, w: 9, h: 0.7, margin: 0,
        fontSize: 28, bold: true, fontFace: FONT,
        color: C.cardWhite, align: "left",
    });
    s.addText("By use case, not by hype.", {
        x: 0.5, y: 1.1, w: 9, h: 0.4, margin: 0,
        fontSize: 14, italic: true, fontFace: FONT,
        color: C.amber, align: "left",
    });

    // 4 rows: condition  →  recommendation
    const rows = [
        { cond: "Mature low-complexity, stable behaviour",
          rec:  "Classical baselines + lightweight AE / LSTM",
          why:  "Interpretable, cheap, decisive in real deployments" },
        { cond: "Multivariate industrial monitoring",
          rec:  "Graph-based methods (GDN, MTAD-GAT)",
          why:  "Accuracy + built-in root-cause explanation" },
        { cond: "Long sequences, high volume, compute available",
          rec:  "Transformer-based — esp. TimesNet",
          why:  "Multi-scale modelling, parallel training, strong benchmarks" },
        { cond: "Medium-term big bet",
          rec:  "Self-supervised pretraining + graph-aware fine-tuning",
          why:  "Changes the economics — one encoder, many sites, little labelled data" },
    ];
    const yStart = 1.7, rowH = 0.85;
    for (let i = 0; i < rows.length; i++) {
        const y = yStart + i * rowH;
        s.addText(rows[i].cond, {
            x: 0.5, y, w: 3.5, h: rowH, margin: 0,
            fontSize: 13, bold: true, fontFace: FONT,
            color: C.textOnDark, align: "left", valign: "middle",
        });
        // arrow
        s.addText("→", {
            x: 4.0, y, w: 0.3, h: rowH, margin: 0,
            fontSize: 18, fontFace: FONT, color: C.amber,
            align: "center", valign: "middle",
        });
        s.addText(rows[i].rec, {
            x: 4.35, y, w: 5.2, h: rowH / 2, margin: 0,
            fontSize: 14, bold: true, fontFace: FONT,
            color: C.cardWhite, align: "left", valign: "bottom",
        });
        s.addText(rows[i].why, {
            x: 4.35, y: y + rowH / 2, w: 5.2, h: rowH / 2, margin: 0,
            fontSize: 11, italic: true, fontFace: FONT,
            color: C.textMuted, align: "left", valign: "top",
        });
    }
    badge(s, "Rayhanul Kabir", 5, 5, true);

    s.addNotes(
        "Our team verdict — and this is what the brief explicitly asks us to deliver: " +
        "our opinion on which approaches are most promising. We do not believe in a " +
        "single winner. We believe in matching the method to the use case. " +
        "For mature, low-complexity applications with stable behaviour, classical " +
        "baselines plus lightweight autoencoder or LSTM detectors remain the most " +
        "cost-effective choice — their interpretability and maintenance cost are " +
        "decisive in real deployments. " +
        "For multivariate industrial monitoring with rich cross-sensor structure, " +
        "graph-based methods are currently the most attractive — they combine " +
        "competitive accuracy with a built-in explanation of which sensors are " +
        "involved in an alarm. " +
        "For high-volume, long-sequence applications where compute is available, " +
        "transformer architectures — and in particular TimesNet, which explicitly " +
        "captures multiple time scales — are the most likely path to further accuracy " +
        "gains in the next years. " +
        "In the medium term, we expect the largest practical impact from self-" +
        "supervised pretraining: a foundation model that has seen vast amounts of " +
        "unlabelled time series and can be adapted to a new asset with minutes of " +
        "fine-tuning would change the economics more than any single architectural " +
        "advance. Combine pretrained encoders with graph-aware fine-tuning and " +
        "rigorous range-based evaluation, and that is, in our view, the most " +
        "promising direction the field can pursue."
    );
}

// ---------- Slide 22 — closing ---------------------------------------------
{
    const s = pres.addSlide();
    s.background = { color: C.navy };

    s.addText("Questions?", {
        x: 0.5, y: 1.7, w: 9, h: 1.3, margin: 0,
        fontSize: 80, bold: true, fontFace: FONT,
        color: C.amber, align: "center",
    });
    s.addText("Team 13   ·   Anomaly Detection for Time Series Data", {
        x: 0.5, y: 3.2, w: 9, h: 0.4, margin: 0,
        fontSize: 16, fontFace: FONT, color: C.cardWhite, align: "center",
    });
    s.addText("Simelia Salvo   ·   Mubashar Khan   ·   Harun Kazija   ·   Rayhanul Kabir", {
        x: 0.5, y: 3.7, w: 9, h: 0.35, margin: 0,
        fontSize: 12, fontFace: FONT, color: C.textOnDark, align: "center",
    });
    s.addText("Full reference list (20 papers) in the term paper.", {
        x: 0.5, y: 4.3, w: 9, h: 0.3, margin: 0,
        fontSize: 11, italic: true, fontFace: FONT,
        color: C.textMuted, align: "center",
    });
    s.addNotes(
        "Thank you for your attention. We are happy to take questions on any of the " +
        "four families — classical baselines, reconstruction and forecasting, " +
        "transformers, or graphs and self-supervised — and on the team verdict. " +
        "The full reference list — twenty papers — is in the term paper."
    );
}

// ============================================================ WRITE
pres.writeFile({ fileName: "Team13_Anomaly_Detection_Slides.pptx" })
    .then(f => console.log("Wrote", f))
    .catch(e => { console.error(e); process.exit(1); });
