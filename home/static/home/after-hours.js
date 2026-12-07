(() => {
    const account = document.querySelector("[data-aa-account]");
    if (!account) return;
    const summary = account.querySelector("summary");

    document.addEventListener("click", (event) => {
        if (account.open && !account.contains(event.target) && !document.querySelector("dialog[open]")) {
            account.open = false;
        }
    });

    account.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && account.open) {
            event.preventDefault();
            account.open = false;
            summary.focus();
        }
    });
})();

(() => {
    document.querySelectorAll("[data-carrossel]").forEach((carrossel) => {
        const trilho = carrossel.querySelector(".aa-carrossel-trilho");
        carrossel.querySelectorAll("[data-carrossel-passo]").forEach((botao) => {
            botao.addEventListener("click", () => {
                const passo = Number(botao.dataset.carrosselPasso);
                const fim = trilho.scrollWidth - trilho.clientWidth;
                if (passo > 0 && trilho.scrollLeft >= fim - 1) {
                    trilho.scrollTo({ left: 0 });
                } else if (passo < 0 && trilho.scrollLeft <= 1) {
                    trilho.scrollTo({ left: fim });
                } else {
                    trilho.scrollBy({ left: passo * trilho.clientWidth });
                }
            });
        });
    });
})();