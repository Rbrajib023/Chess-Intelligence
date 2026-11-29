
document.addEventListener("DOMContentLoaded", () => {

    // =====================================
    // 1. LATEST GAME ANALYSIS LOADING STATE
    // =====================================

    const analyseForm = document.getElementById("analyse-form");
    const analyseButton = document.getElementById("analyse-button");
    const buttonText = document.getElementById("button-text");
    const buttonLoading = document.getElementById("button-loading");

    if (analyseForm) {
        analyseForm.addEventListener("submit", () => {

            if (analyseButton) {
                analyseButton.disabled = true;
            }

            if (buttonText) {
                buttonText.hidden = true;
            }

            if (buttonLoading) {
                buttonLoading.hidden = false;
            }
        });
    }


    // =====================================
    // 2. GAME HISTORY SEARCH
    // =====================================

    const gameSearch = document.getElementById("game-search");
    const gameCards = document.querySelectorAll(".game-card");
    const noGameResults = document.getElementById("no-game-results");

    if (gameSearch) {

        gameSearch.addEventListener("input", () => {

            const query = gameSearch.value.trim().toLowerCase();
            let visibleCount = 0;

            gameCards.forEach(card => {

                const searchableText = (
                    card.dataset.search || card.textContent
                ).toLowerCase();

                const matches = searchableText.includes(query);

                card.hidden = !matches;

                if (matches) {
                    visibleCount++;
                }
            });

            if (noGameResults) {
                noGameResults.hidden = visibleCount !== 0;
            }
        });
    }


    // =====================================
    // 3. PGN FILE SELECTION
    // =====================================

    const pgnFileInput = document.getElementById("pgn-file");
    const fileLabel = document.getElementById("file-label");

    if (pgnFileInput && fileLabel) {

        pgnFileInput.addEventListener("change", () => {

            const file = pgnFileInput.files[0];

            if (!file) {
                fileLabel.textContent = "Choose a PGN file";
                return;
            }

            const isPgn = file.name.toLowerCase().endsWith(".pgn");
            const maxSize = 5 * 1024 * 1024;

            if (!isPgn) {
                alert("Please select a .pgn file.");
                pgnFileInput.value = "";
                fileLabel.textContent = "Choose a PGN file";
                return;
            }

            if (file.size > maxSize) {
                alert("File is too large. Maximum size is 5 MB.");
                pgnFileInput.value = "";
                fileLabel.textContent = "Choose a PGN file";
                return;
            }

            fileLabel.textContent = file.name;
        });
    }


    // =====================================
    // 4. PGN FORM VALIDATION
    // =====================================

    const pgnForm = document.getElementById("pgn-form");
    const pgnText = document.getElementById("pgn-text");
    const pgnButton = document.getElementById("pgn-button");

    if (pgnForm) {

        pgnForm.addEventListener("submit", event => {

            const hasText = pgnText &&
                pgnText.value.trim().length > 0;

            const hasFile = pgnFileInput &&
                pgnFileInput.files.length > 0;

            if (!hasText && !hasFile) {
                event.preventDefault();
                alert("Please paste PGN text or select a PGN file.");
                return;
            }

            if (pgnButton) {
                pgnButton.disabled = true;
                pgnButton.textContent = "Analysing PGN...";
            }
        });
    }


    // =====================================
    // 5. FLASH MESSAGE DISMISSAL
    // =====================================

    document.querySelectorAll(".flash-message").forEach(message => {

        const closeButton = message.querySelector(".flash-close");

        if (closeButton) {
            closeButton.addEventListener("click", () => {
                message.remove();
            });
        }
    });


    // =====================================
    // 6. BULK IMPORT LOADING STATE
    // =====================================

    const importForms = document.querySelectorAll(
        'form[action*="import-history"]'
    );

    importForms.forEach(form => {

        form.addEventListener("submit", () => {

            const button = form.querySelector('button[type="submit"]');

            if (button) {
                button.disabled = true;
                button.textContent = "Importing games...";
            }
        });
    });


    // =====================================
    // 7. MOVE CLASSIFICATION BADGES
    // =====================================

    const classificationBadges = document.querySelectorAll(
        ".classification-badge"
    );

    classificationBadges.forEach(badge => {

        const classification = badge.textContent.trim().toLowerCase();

        if (classification.startsWith("blunder")) {
            badge.classList.add("blunder");
        } else if (classification.startsWith("mistake")) {
            badge.classList.add("mistake");
        } else if (classification.startsWith("inaccuracy")) {
            badge.classList.add("inaccuracy");
        } else if (classification === "acceptable") {
            badge.classList.add("acceptable");
        }
    });


    // =====================================
    // 8. MOVE SEARCH
    // =====================================

    const moveSearch = document.getElementById("move-search");
    const moveRows = document.querySelectorAll(".move-row");
    const noMoveResults = document.getElementById("no-move-results");

    if (moveSearch) {

        moveSearch.addEventListener("input", () => {

            const query = moveSearch.value.trim().toLowerCase();
            let visibleCount = 0;

            moveRows.forEach(row => {

                const searchableText = (
                    row.textContent + " " +
                    row.dataset.classification
                ).toLowerCase();

                const matches = searchableText.includes(query);

                row.hidden = !matches;

                if (matches) {
                    visibleCount++;
                }
            });

            if (noMoveResults) {
                noMoveResults.hidden = visibleCount !== 0;
            }
        });
    }


    // =====================================
    // 9. MOVE DETAIL INSPECTOR
    // =====================================

    const detailElements = {
        move: document.getElementById("detail-move"),
        player: document.getElementById("detail-player"),
        played: document.getElementById("detail-played"),
        best: document.getElementById("detail-best"),
        before: document.getElementById("detail-before"),
        after: document.getElementById("detail-after"),
        loss: document.getElementById("detail-loss"),
        bestLine: document.getElementById("detail-best-line"),
        fen: document.getElementById("detail-fen"),
        classification: document.getElementById("detail-classification")
    };

    let selectedFen = "";

    function updateMoveDetails(row) {

        if (!row) return;

        // Highlight the selected row.
        moveRows.forEach(item => {
            item.classList.remove("selected");
        });

        row.classList.add("selected");

        // Populate the move inspector.
        const values = {
            move: row.dataset.move || "—",
            player: row.dataset.player || "—",
            played: row.dataset.played || "—",
            best: row.dataset.best || "—",
            before: row.dataset.before || "—",
            after: row.dataset.after || "—",
            loss: row.dataset.loss || "—",
            bestLine: row.dataset.bestLine || "Unavailable",
            fen: row.dataset.fen || "",
            classification: row.dataset.classification || "Unknown"
        };

        Object.entries(values).forEach(([key, value]) => {

            const element = detailElements[key];

            if (!element) return;

            if (key === "fen") {
                element.textContent = value || "FEN unavailable";
            } else {
                element.textContent = value;
            }
        });

        selectedFen = values.fen;

        // Apply classification styling to the inspector badge.
        if (detailElements.classification) {

            const badge = detailElements.classification;

            badge.className = "classification-badge";

            const classification = values.classification.toLowerCase();

            if (classification.startsWith("blunder")) {
                badge.classList.add("blunder");
            } else if (classification.startsWith("mistake")) {
                badge.classList.add("mistake");
            } else if (classification.startsWith("inaccuracy")) {
                badge.classList.add("inaccuracy");
            } else if (classification === "acceptable") {
                badge.classList.add("acceptable");
            }
        }
    }


    // Mouse and keyboard selection.
    moveRows.forEach(row => {

        row.addEventListener("click", () => {
            updateMoveDetails(row);
        });

        row.addEventListener("keydown", event => {

            if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                updateMoveDetails(row);
            }
        });
    });


    // =====================================
    // 10. COPY FEN
    // =====================================

    const copyFenButton = document.getElementById("copy-fen-button");

    if (copyFenButton) {

        copyFenButton.addEventListener("click", async () => {

            if (!selectedFen) {
                alert("Select a move first.");
                return;
            }

            try {

                await navigator.clipboard.writeText(selectedFen);

                copyFenButton.textContent = "Copied!";

                setTimeout(() => {
                    copyFenButton.textContent = "Copy FEN";
                }, 1500);

            } catch (error) {

                alert("Could not copy FEN. Please copy it manually.");

            }
        });
    }


    console.log("Chess Intelligence initialized successfully.");

});

