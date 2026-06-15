/**
 * build_optimizer_section.js
 *
 * Generates optimizer_section_Rayhanul.docx — Rayhanul Kabir's 1–2 page
 * contribution to the project term paper, covering the optimiser sweep.
 *
 * Output: paper/optimizer_section_Rayhanul.docx
 * Run with: node build_optimizer_section.js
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
    const header = ["Model", "Optimiser", "Test acc.", "Precision", "Recall", "F1", "AUC"];
    const headRow = new TableRow({
        children: header.map((h, i) => cell(h, {
            w: W[i], bold: true, shade: "E8EEF4", align: AlignmentType.CENTER,
        })),
        tableHeader: true,
    });

    // pulled from outputs/figures/optimizer_sweep/results.csv
    const rows = [
        ["CNN", "SGD",   "0.712", "1.000", "0.136", "0.240", "0.804"],
        ["CNN", "Adam",  "0.697", "0.556", "0.455", "0.500", "0.775"],   // best F1
        ["CNN", "AdamW", "0.712", "1.000", "0.136", "0.240", "0.906"],   // best AUC
        ["MLP", "SGD",   "0.667", "0.000", "0.000", "0.000", "0.613"],
        ["MLP", "Adam",  "0.667", "0.000", "0.000", "0.000", "0.639"],
        ["MLP", "AdamW", "0.667", "0.000", "0.000", "0.000", "0.572"],
    ];

    const tableRows = [headRow].concat(rows.map(r => new TableRow({
        children: r.map((v, i) => {
            const isBestF1  = (r[0] === "CNN" && r[1] === "Adam");
            const isBestAUC = (r[0] === "CNN" && r[1] === "AdamW");
            const shade = isBestF1 ? "FFF4E6" : isBestAUC ? "E6F2FF" : undefined;
            return cell(v, {
                w: W[i], align: AlignmentType.CENTER,
                bold: (isBestF1 || isBestAUC), shade,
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
    const fig = fs.readFileSync("../outputs/figures/optimizer_sweep/analysis.png");
    return [
        new Paragraph({
            alignment: AlignmentType.CENTER,
            spacing: { before: 200, after: 80 },
            children: [new ImageRun({
                type: "png", data: fig,
                transformation: { width: 540, height: 380 },
                altText: { title: "Optimiser sweep analysis", description: "Four-panel summary.", name: "optimizer_sweep_analysis" },
            })],
        }),
        new Paragraph({
            alignment: AlignmentType.CENTER,
            spacing: { after: 200 },
            children: [
                new TextRun({ text: "Fig. 1.", font: FONT, size: 20, bold: true, color: GREY }),
                new TextRun({
                    text: "  Optimiser sweep across both architectures. " +
                          "Test-set F1 is highest with Adam (balanced " +
                          "precision/recall); ROC-AUC is highest with " +
                          "AdamW (best underlying ranking). SGD’s best " +
                          "epoch is 29 of 30, indicating it was still " +
                          "improving when training ended. The MLP " +
                          "remains at the majority-class baseline for " +
                          "every optimiser.",
                    font: FONT, size: 20, italics: true, color: GREY,
                }),
            ],
        }),
    ];
}

const doc = new Document({
    creator: "Rayhanul Kabir",
    title: "Optimiser Sweep — Section",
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
                    text: "SGD vs Adam vs AdamW: An Empirical Comparison on " +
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
                    text: "Contributor: Rayhanul Kabir",
                    font: FONT, size: 22, color: GREY,
                })],
            }),

            heading("1. Hyperparameter under study and its motivation"),
            bodyPara([
                "The hyperparameter assigned to me for this project is the " +
                "optimiser used to update the network weights from the " +
                "gradient: stochastic gradient descent (SGD, with momentum), " +
                "Adam, or AdamW. Although all three optimisers minimise the " +
                "same loss using the same gradient, they differ markedly in " +
                "how they translate that gradient into a parameter update. " +
                "SGD takes a fixed step in the negative-gradient direction; " +
                "Adam [1] tracks per-parameter running averages of the " +
                "gradient and the squared gradient and uses them to set an " +
                "adaptive per-parameter step; AdamW [2] additionally decouples " +
                "the weight-decay term from the gradient update, fixing a " +
                "subtle interaction between L2 regularisation and adaptive " +
                "step sizes that biases the original Adam implementation. The " +
                "choice maps onto the lecture topic ",
                bodyText("“Model learning — loss & cost function”", { italics: true }),
                " and indirectly onto ",
                bodyText("“Overfitting and regularisation”", { italics: true }),
                " through the weight-decay coupling.",
            ]),
            bodyPara([
                bodyText(
                    "I chose optimiser choice because it is the only categorical " +
                    "hyperparameter in our team's set of four, so investigating " +
                    "it required reasoning about distinct algorithmic dynamics " +
                    "rather than continuous tuning, which made it a cleaner test " +
                    "of what the lecture taught about adaptive versus non-" +
                    "adaptive optimisation."
                ),
            ]),

            heading("2. Experimental setup"),
            bodyPara([
                "All other hyperparameters were held fixed. Both architectures " +
                "from ",
                bodyText("src/models.py", { font: "Consolas", size: 20 }),
                " were tested. Training used learning rate 10⁻³, batch " +
                "size 32, dropout = 0.0, cross-entropy loss, geometric-only " +
                "augmentation, a stratified 70 / 15 / 15 split " +
                "(303 / 65 / 66 images), random seed 42, maximum 30 epochs, " +
                "and early stopping on validation loss with patience 5. " +
                "Optimiser configurations were SGD with momentum 0.9, Adam " +
                "with default β values, and AdamW with default β values and " +
                "decoupled weight decay. Each (model, optimiser) combination " +
                "was logged as a separate MLflow run under the experiment ",
                bodyText("optimizer-sweep-Rayhanul", { font: "Consolas", size: 20 }),
                " and tagged with the contributor name. Six runs were " +
                "produced in total.",
            ]),

            heading("3. Results"),
            bodyPara([
                "Table 1 lists the test-set metrics for every configuration; " +
                "Fig. 1 visualises the same data along four diagnostic " +
                "dimensions. The CNN’s best F1 row (Adam) is highlighted in " +
                "amber, and the best AUC row (AdamW) is highlighted in blue.",
            ]),
            new Paragraph({
                alignment: AlignmentType.CENTER,
                spacing: { before: 100, after: 80 },
                children: [new TextRun({
                    text: "TABLE I.  Sweep results across both models. " +
                          "Best CNN F1 amber; best CNN AUC blue.",
                    font: FONT, size: 20, bold: true, color: GREY,
                })],
            }),
            buildResultsTable(),
            ...figureBlock(),

            heading("4. Discussion"),
            bodyPara([
                "The CNN curve in Fig. 1 produces an unusual but instructive " +
                "result: the optimiser that wins on F1 is not the optimiser " +
                "that wins on ROC-AUC. Adam wins on F1 (0.500) by producing " +
                "balanced predictions (precision = 0.556, recall = 0.455). " +
                "AdamW wins on ROC-AUC (0.906) by producing an excellent " +
                "underlying ranking, but its decision threshold is " +
                "under-calibrated — precision = 1.000 with recall = 0.136. " +
                "SGD is similarly conservative (precision = 1.000, " +
                "recall = 0.136) and, importantly, did not converge within " +
                "the 30-epoch training budget (best epoch = 29). With a " +
                "larger budget, SGD could plausibly match or exceed Adam.",
            ]),
            bodyPara([
                "The implication is that the team default (Adam) is the " +
                "right operating point if the metric of interest is F1 at " +
                "the 0.5 threshold. ",
                bodyText(
                    "My commitment is that AdamW would be the better choice if " +
                    "the team tuned a decision threshold on the validation set, " +
                    "because AdamW's superior ranking (AUC = 0.906, the highest " +
                    "in the entire project) would then translate into a " +
                    "calibrated decision instead of the conservative argmax it " +
                    "currently produces."
                ),
            ]),
            bodyPara([
                "The MLP rows constitute a clean null result, identical to the " +
                "pattern observed across all four team sweeps: F1 = 0.000 for " +
                "every optimiser tested. As in the other sections, this is not " +
                "a failure of optimiser tuning but evidence that no choice of " +
                "hyperparameter can rescue a model whose inductive bias is " +
                "mismatched to the task. The CNN moves cleanly with the " +
                "optimiser choice; the MLP does not.",
            ]),
            bodyPara([
                bodyText(
                    "What surprised me most was that the optimiser with the " +
                    "best ranking (AdamW) was not the optimiser with the best " +
                    "F1 (Adam); given more compute the next experiment I would " +
                    "run is SGD with a cosine learning-rate schedule, since SGD " +
                    "did not converge within our 30-epoch budget."
                ),
            ]),

            heading("5. Limitations"),
            bodyPara([
                "Each optimiser has its own optimal learning rate. I held " +
                "lr = 10⁻³, which is well-tuned for Adam but is known to be " +
                "too small for vanilla SGD; a proper SGD comparison would " +
                "test lr ∈ {10⁻², 10⁻¹}. This sweep therefore " +
                "underestimates SGD. SGD did not converge within the 30-epoch " +
                "budget (best epoch = 29 of 30), reinforcing the same point. " +
                "The sweep used a single random seed and a small test set " +
                "(n = 66); the threshold-calibration pattern observed at " +
                "SGD and AdamW (precision = 1.000) is suspicious enough that " +
                "three-seed averaging would tighten the conclusion. No " +
                "learning-rate scheduler was tested.",
            ]),

            heading("6. Contribution statement"),
            bodyPara([
                "I, ",
                bodyText("Rayhanul Kabir", { bold: true }),
                ", designed and implemented the optimiser-choice sweep for " +
                "Team 13. Specifically I authored ",
                bodyText("src/sweep_optimizer.py", { font: "Consolas", size: 20 }),
                " and the analysis code, ran all 6 MLflow runs under the " +
                "experiment ",
                bodyText("optimizer-sweep-Rayhanul", { font: "Consolas", size: 20 }),
                ", produced Table I and Fig. 1 from the resulting metrics, " +
                "and wrote this section.",
            ]),

            heading("References"),
            new Paragraph({
                spacing: { after: 60, line: 264 },
                indent: { left: 360, hanging: 360 },
                children: [new TextRun({
                    text: "[1]\tD. P. Kingma and J. Ba, “Adam: A method " +
                          "for stochastic optimization,” in Proc. ICLR, " +
                          "2015.",
                    font: FONT, size: 20,
                })],
            }),
            new Paragraph({
                spacing: { after: 60, line: 264 },
                indent: { left: 360, hanging: 360 },
                children: [new TextRun({
                    text: "[2]\tI. Loshchilov and F. Hutter, “Decoupled " +
                          "weight decay regularization,” in Proc. ICLR, " +
                          "2019.",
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
    fs.writeFileSync("optimizer_section_Rayhanul.docx", buf);
    console.log("Wrote optimizer_section_Rayhanul.docx");
}).catch(err => { console.error(err); process.exit(1); });
