/**
 * build_batch_section.js
 *
 * Generates batch_section_Harun.docx — Harun Kazija's 1–2 page contribution
 * to the project term paper, covering the batch-size sweep.
 *
 * Output: paper/batch_section_Harun.docx
 * Run with: node build_batch_section.js
 */

const fs = require("fs");
const {
    Document, Packer, Paragraph, TextRun, AlignmentType,
    Table, TableRow, TableCell, WidthType, BorderStyle, ShadingType, ImageRun,
} = require("docx");

const FONT = "Times New Roman";
const RED  = "C0392B";
const GREY = "595959";
const RULE = "BFBFBF";

function bodyText(t, x = {}) { return new TextRun({ text: t, font: FONT, size: 22, ...x }); }
function bodyPara(c, x = {}) {
    return new Paragraph({
        alignment: AlignmentType.JUSTIFIED,
        spacing: { after: 120, line: 276 },
        children: c.map(v => (typeof v === "string" ? bodyText(v) : v)),
        ...x,
    });
}
function meText(t) {
    return new TextRun({ text: t, font: FONT, size: 22, italics: true, color: RED });
}
function heading(t) {
    return new Paragraph({
        spacing: { before: 240, after: 100 },
        children: [new TextRun({ text: t, font: FONT, size: 24, bold: true })],
    });
}
function cell(t, opts = {}) {
    const border = { style: BorderStyle.SINGLE, size: 1, color: RULE };
    return new TableCell({
        width: { size: opts.w || 1500, type: WidthType.DXA },
        borders: { top: border, bottom: border, left: border, right: border },
        shading: opts.shade ? { fill: opts.shade, type: ShadingType.CLEAR } : undefined,
        margins: { top: 80, bottom: 80, left: 110, right: 110 },
        children: [new Paragraph({
            alignment: opts.align || AlignmentType.LEFT,
            children: [new TextRun({ text: t, font: FONT, size: 20, bold: !!opts.bold })],
        })],
    });
}

function buildResultsTable() {
    const W = [1100, 1450, 1450, 1300, 1300, 1300, 1100];
    const header = ["Model", "Batch", "Test acc.", "Precision", "Recall", "F1", "AUC"];
    const headRow = new TableRow({
        children: header.map((h, i) => cell(h, {
            w: W[i], bold: true, shade: "E8EEF4", align: AlignmentType.CENTER,
        })),
        tableHeader: true,
    });

    // pulled from outputs/figures/batch_sweep/results.csv
    const rows = [
        ["CNN", "8",   "0.712", "1.000", "0.136", "0.240", "0.738"],
        ["CNN", "16",  "0.727", "1.000", "0.182", "0.308", "0.878"],
        ["CNN", "32",  "0.697", "0.556", "0.455", "0.500", "0.775"],   // best F1
        ["CNN", "64",  "0.697", "1.000", "0.091", "0.167", "0.934"],
        ["CNN", "128", "0.697", "1.000", "0.091", "0.167", "0.771"],
        ["MLP", "8",   "0.667", "0.000", "0.000", "0.000", "0.671"],
        ["MLP", "16",  "0.667", "0.000", "0.000", "0.000", "0.511"],
        ["MLP", "32",  "0.667", "0.000", "0.000", "0.000", "0.639"],
        ["MLP", "64",  "0.667", "0.000", "0.000", "0.000", "0.635"],
        ["MLP", "128", "0.667", "0.000", "0.000", "0.000", "0.605"],
    ];

    const tableRows = [headRow].concat(rows.map(r => new TableRow({
        children: r.map((v, i) => {
            const isBest = (r[0] === "CNN" && r[1] === "32");
            return cell(v, {
                w: W[i], align: AlignmentType.CENTER, bold: isBest,
                shade: isBest ? "FFF4E6" : undefined,
            });
        }),
    })));

    return new Table({
        width: { size: W.reduce((a, b) => a + b, 0), type: WidthType.DXA },
        columnWidths: W,
        rows: tableRows,
    });
}

function figureBlock() {
    const fig = fs.readFileSync("../outputs/figures/batch_sweep/analysis.png");
    return [
        new Paragraph({
            alignment: AlignmentType.CENTER,
            spacing: { before: 200, after: 80 },
            children: [new ImageRun({
                type: "png", data: fig,
                transformation: { width: 540, height: 380 },
                altText: { title: "Batch sweep analysis", description: "Four-panel summary.", name: "batch_sweep_analysis" },
            })],
        }),
        new Paragraph({
            alignment: AlignmentType.CENTER,
            spacing: { after: 200 },
            children: [
                new TextRun({ text: "Fig. 1.", font: FONT, size: 20, bold: true, color: GREY }),
                new TextRun({
                    text: "  Batch-size sweep across both architectures " +
                          "(log₂ x-axis). The CNN test-F1 peaks at " +
                          "batch = 32; ROC-AUC peaks at batch = 64 because " +
                          "of an under-calibrated decision threshold. " +
                          "The MLP remains at the baseline for every batch.",
                    font: FONT, size: 20, italics: true, color: GREY,
                }),
            ],
        }),
    ];
}

const doc = new Document({
    creator: "Harun Kazija",
    title: "Batch-Size Sweep — Section",
    styles: { default: { document: { run: { font: FONT, size: 22 } } } },
    sections: [{
        properties: {
            page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 } },
        },
        children: [
            new Paragraph({
                alignment: AlignmentType.CENTER,
                spacing: { after: 60 },
                children: [new TextRun({
                    text: "Batch Size and Gradient Noise: An Empirical Sweep on " +
                          "MVTec AD (Pill)",
                    font: FONT, size: 28, bold: true,
                })],
            }),
            new Paragraph({
                alignment: AlignmentType.CENTER,
                spacing: { after: 60 },
                children: [new TextRun({
                    text: "Section [X] of the Project Term Paper — Team 13",
                    font: FONT, size: 22, italics: true, color: GREY,
                })],
            }),
            new Paragraph({
                alignment: AlignmentType.CENTER,
                spacing: { after: 240 },
                children: [new TextRun({
                    text: "Contributor: Harun Kazija",
                    font: FONT, size: 22, color: GREY,
                })],
            }),

            heading("1. Hyperparameter under study and its motivation"),
            bodyPara([
                "The hyperparameter assigned to me for this project is the " +
                "mini-batch size used by the data loader and by the optimiser " +
                "at each step. Batch size has a less direct effect than the " +
                "learning rate but is no less important: each mini-batch " +
                "produces a noisy estimate of the true gradient, and the level " +
                "of that noise depends on the batch size [1]. Small batches " +
                "produce noisy gradients that act as an implicit regulariser, " +
                "while large batches produce smoother gradient estimates that " +
                "allow faster per-epoch progress at the risk of converging to " +
                "sharper, less generalisable minima. The choice maps onto two " +
                "lecture topics simultaneously — ",
                bodyText("“Model learning”", { italics: true }),
                " (because batch size influences the optimisation trajectory) " +
                "and ",
                bodyText("“Overfitting and regularisation”", { italics: true }),
                " (because gradient noise is itself a regulariser).",
            ]),
            bodyPara([
                bodyText(
                    "I chose batch size because it sits at the intersection of " +
                    "compute cost and generalisation: it is the only " +
                    "hyperparameter that affects both wall-clock training time " +
                    "and the implicit gradient-noise level the lecture " +
                    "identifies as a source of regularisation, which made the " +
                    "trade-off particularly interesting to map empirically."
                ),
            ]),

            heading("2. Experimental setup"),
            bodyPara([
                "All other hyperparameters were held fixed. Both architectures " +
                "from ",
                bodyText("src/models.py", { font: "Consolas", size: 20 }),
                " were tested. Training used the Adam optimiser at " +
                "learning rate 10⁻³, dropout = 0.0, cross-entropy loss, " +
                "geometric-only augmentation, a stratified 70 / 15 / 15 split " +
                "(303 / 65 / 66 images), random seed 42, maximum 30 epochs, " +
                "and early stopping on validation loss with patience 5. " +
                "Batch sizes tested were ",
                bodyText("batch ∈ {8, 16, 32, 64, 128}", { italics: true }),
                ". Each (model, batch) combination was logged as a separate " +
                "MLflow run under the experiment ",
                bodyText("batch-sweep-Harun", { font: "Consolas", size: 20 }),
                " and tagged with the contributor name. Ten runs were produced " +
                "in total.",
            ]),

            heading("3. Results"),
            bodyPara([
                "Table 1 lists the test-set metrics for every configuration; " +
                "Fig. 1 visualises the same data along four diagnostic " +
                "dimensions.",
            ]),
            new Paragraph({
                alignment: AlignmentType.CENTER,
                spacing: { before: 100, after: 80 },
                children: [new TextRun({
                    text: "TABLE I.  Sweep results across both models. " +
                          "Best CNN F1 row highlighted.",
                    font: FONT, size: 20, bold: true, color: GREY,
                })],
            }),
            buildResultsTable(),
            ...figureBlock(),

            heading("4. Discussion"),
            bodyPara([
                "The CNN curve in Fig. 1 reveals a more nuanced relationship " +
                "between batch size and final performance than the simple " +
                "“smaller is better” rule sometimes invoked in the literature. " +
                "Test F1 peaks at batch = 32 (F1 = 0.500); ROC-AUC, however, " +
                "peaks at batch = 64 (AUC = 0.934). The two metrics disagree " +
                "because they measure different things: AUC measures the " +
                "quality of the underlying ranking of test samples by their " +
                "predicted probability, while F1 measures the balance of " +
                "precision and recall at the fixed 0.5 decision threshold. " +
                "At batch = 64 (and at the small-batch end, 8 and 16), the " +
                "model produces an excellent ranking but an under-calibrated " +
                "threshold — precision is 1.000 across these three " +
                "configurations, but recall is 0.091–0.182, meaning the " +
                "model flags very few samples. Batch = 32 is unique in this " +
                "sweep for producing a balanced classifier (precision = 0.556, " +
                "recall = 0.455), and it is that balance, not a superior " +
                "ranking, that gives it the highest F1.",
            ]),
            bodyPara([
                "The implication is that the team default (batch = 32) is " +
                "indeed the right operating point on this dataset, but the " +
                "story to tell about it is more sophisticated than “small " +
                "batches generalise better” [1]. ",
                bodyText(
                    "My commitment is that F1 alone is misleading at the larger " +
                    "batch sizes: AUC reveals genuinely strong ranking quality " +
                    "at batch = 64 (AUC = 0.934), and the apparent F1 collapse " +
                    "is a threshold-calibration issue rather than a learning " +
                    "failure."
                ),
            ]),
            bodyPara([
                "The MLP rows constitute a clean null result, identical to " +
                "the pattern observed across all four team sweeps: " +
                "F1 = 0.000 for every batch size tested. As in the other " +
                "sections, this is not a failure of batch-size tuning but " +
                "evidence that no choice of hyperparameter can rescue a " +
                "model whose inductive bias is mismatched to the task. The " +
                "CNN moves cleanly with batch size; the MLP does not move " +
                "at all.",
            ]),
            bodyPara([
                bodyText(
                    "What surprised me most was that precision = 1.000 appeared " +
                    "in four of the five batch sizes; the next experiment I " +
                    "would run is a decision-threshold sweep on the validation " +
                    "set at batch = 64 to determine whether the apparently weak " +
                    "F1 is recoverable simply by adjusting the threshold."
                ),
            ]),

            heading("5. Limitations"),
            bodyPara([
                "The sweep used a single random seed; the threshold-" +
                "calibration pattern (precision = 1.000 for four of five CNN " +
                "configurations) is suspicious enough that three-seed " +
                "averaging would tighten the conclusion. The learning rate " +
                "was held at 10⁻³; the well-known linear-scaling rule " +
                "predicts that doubling the batch size approximately doubles " +
                "the optimal learning rate [2], so a joint (lr, batch) sweep " +
                "would be the proper follow-up. The test set is small " +
                "(n = 66), with ~1.5 pp accuracy uncertainty per metric. " +
                "Per-epoch wall time was not measured; a wall-time-versus-" +
                "quality plot would be the engineering-focused follow-up " +
                "this analysis does not provide.",
            ]),

            heading("6. Contribution statement"),
            bodyPara([
                "I, ",
                bodyText("Harun Kazija", { bold: true }),
                ", designed and implemented the batch-size sweep for " +
                "Team 13. Specifically I authored ",
                bodyText("src/sweep_batch.py", { font: "Consolas", size: 20 }),
                " and the analysis code, ran all 10 MLflow runs under the " +
                "experiment ",
                bodyText("batch-sweep-Harun", { font: "Consolas", size: 20 }),
                ", produced Table I and Fig. 1 from the resulting metrics, " +
                "and wrote this section.",
            ]),

            heading("References"),
            new Paragraph({
                spacing: { after: 60, line: 264 },
                indent: { left: 360, hanging: 360 },
                children: [new TextRun({
                    text: "[1]\tN. S. Keskar, D. Mudigere, J. Nocedal, " +
                          "M. Smelyanskiy, and P. T. P. Tang, " +
                          "“On large-batch training for deep learning: " +
                          "Generalization gap and sharp minima,” in " +
                          "Proc. ICLR, 2017.",
                    font: FONT, size: 20,
                })],
            }),
            new Paragraph({
                spacing: { after: 60, line: 264 },
                indent: { left: 360, hanging: 360 },
                children: [new TextRun({
                    text: "[2]\tP. Goyal et al., “Accurate, large minibatch " +
                          "SGD: Training ImageNet in 1 hour,” arXiv " +
                          "preprint arXiv:1706.02677, 2017.",
                    font: FONT, size: 20,
                })],
            }),
            new Paragraph({
                spacing: { after: 60, line: 264 },
                indent: { left: 360, hanging: 360 },
                children: [new TextRun({
                    text: "[3]\tM. Zaharia et al., “Accelerating the " +
                          "machine learning lifecycle with MLflow,” " +
                          "IEEE Data Engineering Bulletin, vol. 41, no. 4, " +
                          "pp. 39–45, 2018.",
                    font: FONT, size: 20,
                })],
            }),
        ],
    }],
});

Packer.toBuffer(doc).then(buf => {
    fs.writeFileSync("batch_section_Harun.docx", buf);
    console.log("Wrote batch_section_Harun.docx");
}).catch(err => { console.error(err); process.exit(1); });
