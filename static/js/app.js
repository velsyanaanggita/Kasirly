
// ==========================================
// DARK MODE & LIGHT MODE
// ==========================================

document.addEventListener("DOMContentLoaded", function () {

    const themeToggle = document.getElementById("themeToggle");
    const root = document.documentElement;

    if (themeToggle) {

        themeToggle.addEventListener("click", function () {

            const currentTheme = root.getAttribute("data-theme");

            const newTheme =
                currentTheme === "dark" ? "light" : "dark";

            root.setAttribute("data-theme", newTheme);

            // Simpan tema yang dipilih
            try {
                localStorage.setItem("wp-theme", newTheme);
            } catch (error) {
                console.warn("Tema tidak dapat disimpan.");
            }

        });

    }

});

// ==========================================
// PREVIEW FOTO PRODUK
// ==========================================

document.addEventListener("DOMContentLoaded", function () {

    document.querySelectorAll(".photo-input").forEach(function (input) {

        input.addEventListener("change", function () {

            const picker = input.closest(".photo-picker");
            const preview = picker.querySelector(".photo-preview");
            const placeholder = picker.querySelector(".photo-placeholder");

            const file = input.files[0];

            if (!file) {
                preview.hidden = true;
                preview.removeAttribute("src");
                placeholder.style.display = "flex";
                picker.classList.remove("has-photo");
                return;
            }

            // Validasi ukuran foto
            if (file.size > 2 * 1024 * 1024) {
                alert("Ukuran foto maksimal 2 MB!");
                input.value = "";
                preview.hidden = true;
                preview.removeAttribute("src");
                placeholder.style.display = "flex";
                picker.classList.remove("has-photo");
                return;
            }

            const reader = new FileReader();

            reader.onload = function (event) {
                preview.src = event.target.result;
                preview.hidden = false;

                placeholder.style.display = "none";
                picker.classList.add("has-photo");
            };

            reader.readAsDataURL(file);

        });

    });

});