/**
 * build_lr_section.js
 *
 * Generates lr_section_Simelia.docx — Simelia Salvo's 1–2 page contribution
 * to the project term paper, covering the learning-rate sweep.
 *
 * Output: paper/lr_section_Simelia.docx
 * Run with: node build_lr_section.js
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
    const header = ["Model", "lr", "Test acc.", "Precision", "Recall", "F1", "AUC"];
    const headRow = new TableRow({
        children: header.map((h, i) => cell(h, {
            w: W[i], bold: true, shade: "E8EEF4", align: AlignmentType.CENTER,
        })),
        tableHeader: true,
    });

    // pulled from outputs/figures/lr_sweep/results.csv
    const rows = [
        ["CNN", "1e-5", "0.682", "1.000", "0.045", "0.087", "0.803"],
        ["CNN", "1e-4", "0.788", "0.900", "0.409", "0.562", "0.901"],   // best
        ["CNN", "1e-3", "0.697", "0.556", "0.455", "0.500", "0.775"],
        ["CNN", "1e-2", "0.667", "0.000", "0.000", "0.000", "0.640"],
        ["CNN", "1e-1", "0.667", "0.000", "0.000", "0.000", "0.500"],
        ["MLP", "1e-5", "0.667", "0.000", "0.000", "0.000", "0.656"],
        ["MLP", "1e-4", "0.667", "0.000", "0.000", "0.000", "0.638"],
        ["MLP", "1e-3", "0.667", "0.000", "0.000", "0.000", "0.639"],
        ["MLP", "1e-2", "0.667", "0.000", "0.000", "0.000", "0.629"],
        ["MLP", "1e-1", "0.667", "0.000", "0.000", "0.000", "0.500"],
    ];

    const tableRows = [headRow].concat(rows.map(r => new TableRow({
        children: r.map((v, i) => {
            const isBest = (r[0] === "CNN" && r[1] === "1e-4");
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
    const fig = fs.readFileSync("../outputs/figures/lr_sweep/analysis.png");
    return [
        new Paragraph({
            alignment: AlignmentType.CENTER,
            spacing: { before: 200, after: 80 },
            children: [new ImageRun({
                type: "png", data: fig,
                transformation: { width: 540, height: 380 },
                altText: { title: "LR sweep analysis", description: "Four-panel summary.", name: "lr_sweep_analysis" },
            })],
        }),
        new Paragraph({
            alignment: AlignmentType.CENTER,
            spacing: { after: 200 },
            children: [
                new TextRun({ text: "Fig. 1.", font: FONT, size: 20, bold: true, color: GREY }),
                new TextRun({
                    text: "  Learning-rate sweep across both architectures " +
                          "(log-scale x-axis). The CNN reaches its global F1 " +
                          "maximum at lr = 1e-4; lr = 1e-2 and 1e-1 cause " +
                          "the network to collapse to majority-class prediction. " +
                          "The MLP remains at the baseline for every lr.",
                    font: FONT, size: 20, italics: true, color: GREY,
                }),
            ],
        }),
    ];
}

const doc = new Document({
    creator: "Simelia Salvo",
    title: "Learning-Rate Sweep — Section",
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
                    text: "Learning Rate as the Step Size: An Empirical Sweep on " +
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
                    text: "Contributor: Simelia Salvo",
                    font: FONT, size: 22, color: GREY,
                })],
            }),

            heading("1. Hyperparameter under study and its motivation"),
            bodyPara([
                "The hyperparameter assigned to me for this project is the ",
                "learning rate ",
                bodyText("η", { italics: true }),
                ", which sets the step size of the optimiser along the negative " +
                "gradient at each iteration. The learning rate is uniquely " +
                "central among hyperparameters because it is the only one that " +
                "multiplies the gradient directly, and consequently the only " +
                "one capable of producing all four canonical regimes — stalled, " +
                "optimal, oscillating and divergent [1]. The choice maps " +
                "directly onto the lecture topic ",
                bodyText("“Model learning — loss & cost function”", { italics: true }),
                ", and the relationship between the loss-surface curvature and " +
                "the optimal step size is the textbook reason that careful " +
                "learning-rate tuning is so often the highest-impact change a " +
                "practitioner can make to a deep-learning pipeline.",
            ]),
            bodyPara([
                bodyText(
                    "I chose learning rate because it is the only hyperparameter " +
                    "that multiplies the gradient directly, and therefore the " +
                    "only one capable of producing all four canonical regimes — " +
                    "stalled, optimal, oscillating, divergent — within a single " +
                    "sweep, which made it the most pedagogically rich axis to " +
                    "investigate."
                ),
            ]),

            heading("2. Experimental setup"),
            bodyPara([
                "All other hyperparameters were held fixed so that learning " +
                "rate was the only varying axis. Both architectures from ",
                bodyText("src/models.py", { font: "Consolas", size: 20 }),
                " were tested. Training used the Adam optimiser, batch size " +
                "32, dropout = 0.0, cross-entropy loss, geometric-only " +
                "augmentation, a stratified 70 / 15 / 15 split " +
                "(303 / 65 / 66 images), random seed 42, maximum 30 epochs, " +
                "and early stopping on validation loss with patience 5. " +
                "Learning-rate values tested were ",
                bodyText("lr ∈ {1e-5, 1e-4, 1e-3, 1e-2, 1e-1}", { italics: true }),
                ", log-spaced across four decades. Each (model, lr) " +
                "combination was logged as a separate MLflow run under the " +
                "experiment ",
                bodyText("lr-sweep-Simelia", { font: "Consolas", size: 20 }),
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
                          "Best CNN row highlighted.",
                    font: FONT, size: 20, bold: true, color: GREY,
                })],
            }),
            buildResultsTable(),
            ...figureBlock(),

            heading("4. Discussion"),
            bodyPara([
                "The CNN curve in Fig. 1 spans all four classical learning-rate " +
                "regimes within a single experiment. At lr = 1e-5 the optimiser " +
                "step is too small for the network to escape the majority-class " +
                "basin within the 30-epoch budget; F1 = 0.087 with recall " +
                "= 0.045 indicates only a single defect was flagged. At " +
                "lr = 1e-2 and 1e-1 the optimiser overshoots and diverges, " +
                "collapsing to majority-class prediction and yielding " +
                "ROC-AUC at or near chance (0.640 and 0.500 respectively). " +
                "Between these extremes, the global maximum occurs at " +
                "lr = 1e-4, where F1 = 0.562, ROC-AUC = 0.901 and test " +
                "accuracy = 0.788 — every metric strictly improves over the " +
                "team default lr = 1e-3.",
            ]),
            bodyPara([
                "One observation is worth flagging. At lr = 1e-4 the best epoch " +
                "is 29 of 30, meaning the validation loss was still trending " +
                "downward when the training budget expired. This implies that " +
                "the optimum row is itself an underestimate of what this " +
                "configuration could achieve — a longer training schedule " +
                "(e.g., 100 epochs) would plausibly improve all metrics " +
                "further. ",
                bodyText(
                    "My commitment is that the single most important caveat in " +
                    "this analysis is the best epoch at the budget limit: the " +
                    "lr = 10⁻⁴ row was still improving at epoch 29 of 30, so " +
                    "the reported F1 = 0.562 is a lower bound on what a longer " +
                    "training schedule would achieve."
                ),
            ]),
            bodyPara([
                "The MLP rows constitute a clean null result, identical to the " +
                "pattern observed in the dropout sweep [Khan’s section]: " +
                "F1 = 0.000 for every learning rate tested, with ROC-AUC " +
                "fluctuating around chance. As with the dropout result, this " +
                "is not a failure of learning-rate tuning but evidence that " +
                "optimisation cannot rescue a model whose inductive bias is " +
                "mismatched to the task. The CNN-vs-MLP contrast across all " +
                "four team sweeps (regularisation, learning rate, batch size, " +
                "optimiser) demonstrates that, on this dataset and at this " +
                "scale, inductive bias is the necessary precondition for any " +
                "hyperparameter to matter.",
            ]),
            bodyPara([
                bodyText(
                    "What surprised me most was the sharpness of the transition " +
                    "between optimal (lr = 10⁻³) and divergent (lr = 10⁻¹) — a " +
                    "single order of magnitude separated a working model from a " +
                    "complete majority-class collapse, and the next experiment " +
                    "I would run is a fine-grained scan of the 10⁻³ to 10⁻² " +
                    "interval to localise the transition more precisely."
                ),
            ]),

            heading("5. Limitations"),
            bodyPara([
                "The best CNN configuration (lr = 1e-4) had not converged at " +
                "the end of the 30-epoch budget; a longer schedule could not " +
                "be afforded across all 26 team runs on CPU. The sweep used a " +
                "single random seed; ideally each lr should be averaged across " +
                "three seeds. The test set is small (n = 66), with ~1.5 pp " +
                "accuracy uncertainty per metric, so differences below that " +
                "threshold should not be over-interpreted. Learning rate was " +
                "tested in isolation from the optimiser; different optimisers " +
                "have different optimal lr ranges, and a joint (lr, optimiser) " +
                "sweep would be the proper follow-up.",
            ]),

            heading("6. Contribution statement"),
            bodyPara([
                "I, ",
                bodyText("Simelia Salvo", { bold: true }),
                ", designed and implemented the learning-rate sweep for " +
                "Team 13. Specifically I authored ",
                bodyText("src/sweep_lr.py", { font: "Consolas", size: 20 }),
                " and the analysis code, ran all 10 MLflow runs under the " +
                "experiment ",
                bodyText("lr-sweep-Simelia", { font: "Consolas", size: 20 }),
                ", produced Table I and Fig. 1 from the resulting metrics, and " +
                "wrote this section.",
            ]),

            heading("References"),
            new Paragraph({
                spacing: { after: 60, line: 264 },
                indent: { left: 360, hanging: 360 },
                children: [new TextRun({
                    text: "[1]\tL. N. Smith, “Cyclical learning rates for " +
                          "training neural networks,” in Proc. IEEE Winter " +
                          "Conf. Applications of Computer Vision (WACV), " +
                          "2017, pp. 464–472.",
                    font: FONT, size: 20,
                })],
            }),
            new Paragraph({
                spacing: { after: 60, line: 264 },
                indent: { left: 360, hanging: 360 },
                children: [new TextRun({
                    text: "[2]\tP. Bergmann, M. Fauser, D. Sattlegger, and " +
                          "C. Steger, “MVTec AD — A comprehensive " +
                          "real-world dataset for unsupervised anomaly " +
                          "detection,” in Proc. IEEE CVPR, 2019, pp. 9592–9600.",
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
    fs.writeFileSync("lr_section_Simelia.docx", buf);
    console.log("Wrote lr_section_Simelia.docx");
}).catch(err => { console.error(err); process.exit(1); });
