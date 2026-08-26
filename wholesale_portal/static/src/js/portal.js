document.addEventListener("DOMContentLoaded", function () {
    var products = [];
    var lineCounter = 0;

    function loadProducts() {
        var xhr = new XMLHttpRequest();
        xhr.open("GET", "/my/products/search?limit=200", true);
        xhr.onreadystatechange = function () {
            if (xhr.readyState === 4 && xhr.status === 200) {
                try {
                    products = JSON.parse(xhr.responseText);
                } catch (e) {
                    console.error("Failed to parse products", e);
                }
            }
        };
        xhr.send();
    }

    function updateTotal(tableId, totalId) {
        var total = 0;
        document.querySelectorAll(tableId + " tbody tr").forEach(function (row) {
            var price = parseFloat(row.querySelector(".price-input")?.value) || 0;
            var qty = parseFloat(row.querySelector(".quantity-input")?.value) || 0;
            total += price * qty;
        });
        var el = document.querySelector(totalId);
        if (el) el.textContent = "\u20AC" + total.toFixed(2);
    }

    function updateSubtotal(row) {
        var price = parseFloat(row.querySelector(".price-input")?.value) || 0;
        var qty = parseFloat(row.querySelector(".quantity-input")?.value) || 0;
        var sub = price * qty;
        var el = row.querySelector(".line-subtotal");
        if (el) el.textContent = "\u20AC" + sub.toFixed(2);
        updateTotal("#order-lines-table", "#order-total");
    }

    function addLine() {
        var tbody = document.querySelector("#order-lines-body");
        if (!tbody) return;
        var lineId = lineCounter++;
        var tr = document.createElement("tr");
        tr.setAttribute("data-line-id", lineId);
        tr.innerHTML =
            '<td class="position-relative">' +
            '<input type="text" class="form-control product-search" placeholder="Search product..." autocomplete="off"/>' +
            '<div class="product-dropdown dropdown-menu position-absolute w-100 shadow" style="z-index:1050;max-height:200px;overflow-y:auto;display:none;"></div>' +
            "</td>" +
            '<td><input type="number" class="form-control price-input text-end" value="0.00" step="0.01" min="0"/></td>' +
            '<td><input type="number" class="form-control quantity-input text-end" value="1" min="1"/></td>' +
            '<td class="text-end fw-medium line-subtotal">\u20AC0.00</td>' +
            '<td class="text-center"><button type="button" class="btn btn-sm btn-outline-danger remove-line-btn"><i class="fa fa-times"></i></button></td>';

        tbody.appendChild(tr);

        var input = tr.querySelector(".product-search");
        var dropdown = tr.querySelector(".product-dropdown");

        input.addEventListener("focus", function () {
            if (products.length === 0) loadProducts();
            doSearch(input, dropdown, "");
        });

        input.addEventListener("input", function () {
            doSearch(input, dropdown, input.value.toLowerCase());
        });

        dropdown.addEventListener("click", function (e) {
            var opt = e.target.closest(".product-option");
            if (!opt) return;
            var id = parseInt(opt.dataset.id, 10);
            var price = parseFloat(opt.dataset.price);
            input.value = opt.dataset.name;
            tr.dataset.productId = id;
            tr.querySelector(".price-input").value = price.toFixed(2);
            dropdown.style.display = "none";
            updateSubtotal(tr);
        });

        tr.querySelector(".price-input").addEventListener("change", function () {
            updateSubtotal(tr);
        });
        tr.querySelector(".quantity-input").addEventListener("change", function () {
            updateSubtotal(tr);
        });
        tr.querySelector(".remove-line-btn").addEventListener("click", function (e) {
            e.preventDefault();
            if (tbody.querySelectorAll("tr").length > 1) {
                tr.remove();
                updateTotal("#order-lines-table", "#order-total");
            } else {
                tr.dataset.productId = "";
                input.value = "";
                tr.querySelector(".price-input").value = "0.00";
                tr.querySelector(".quantity-input").value = "1";
                tr.querySelector(".line-subtotal").textContent = "\u20AC0.00";
                updateTotal("#order-lines-table", "#order-total");
            }
        });
    }

    function doSearch(input, dropdown, query) {
        var filtered = products;
        if (query.length >= 1) {
            filtered = products.filter(function (p) {
                return (
                    p.name.toLowerCase().indexOf(query) !== -1 ||
                    (p.default_code && p.default_code.toLowerCase().indexOf(query) !== -1)
                );
            });
        }
        filtered = filtered.slice(0, 10);

        var html = "";
        for (var i = 0; i < filtered.length; i++) {
            var p = filtered[i];
            html +=
                '<div class="product-option dropdown-item p-2" style="cursor:pointer;" data-id="' +
                p.id +
                '" data-price="' +
                p.list_price +
                '" data-name="' +
                p.name.replace(/"/g, "&quot;") +
                '">' +
                "<strong>" +
                p.name +
                "</strong>" +
                (p.default_code ? ' <span class="text-muted">[' + p.default_code + "]</span>" : "") +
                ' <span class="float-end">\u20AC' +
                p.list_price.toFixed(2) +
                "</span>" +
                "</div>";
        }
        if (!html) {
            html = '<div class="p-2 text-muted">No products found</div>';
        }
        dropdown.innerHTML = html;
        dropdown.style.display = "block";
    }

    document.addEventListener("click", function (e) {
        if (!e.target.closest(".product-search, .product-dropdown")) {
            document.querySelectorAll(".product-dropdown").forEach(function (d) {
                d.style.display = "none";
            });
        }
    });

    var addBtn = document.querySelector("#add-line-btn");
    if (addBtn) {
        addBtn.addEventListener("click", function (e) {
            e.preventDefault();
            e.stopPropagation();
            addLine();
        });
    }

    var orderForm = document.querySelector("#order-form");
    if (orderForm) {
        loadProducts();
        addLine();

        orderForm.addEventListener("submit", function (e) {
            var lines = [];
            document.querySelectorAll("#order-lines-body tr").forEach(function (row) {
                var productId = row.dataset.productId;
                if (productId) {
                    lines.push({
                        product_id: parseInt(productId, 10),
                        price: parseFloat(row.querySelector(".price-input").value) || 0,
                        quantity: parseInt(row.querySelector(".quantity-input").value, 10) || 1,
                    });
                }
            });
            if (lines.length === 0) {
                e.preventDefault();
                alert("Please add at least one product.");
                return false;
            }
            var hidden = document.querySelector("#order_lines");
            if (hidden) hidden.value = JSON.stringify(lines);
            return true;
        });
    }

    var selectAll = document.querySelector("#select-all");
    if (selectAll) {
        selectAll.addEventListener("change", function () {
            var checked = this.checked;
            document.querySelectorAll(".order-checkbox").forEach(function (cb) {
                cb.checked = checked;
            });
            updateSubmitBtn();
        });
    }

    document.querySelectorAll(".order-checkbox").forEach(function (cb) {
        cb.addEventListener("change", updateSubmitBtn);
    });

    function updateSubmitBtn() {
        var checked = document.querySelectorAll(".order-checkbox:checked").length;
        var btn = document.querySelector("#submit-selected-btn");
        if (btn) btn.disabled = checked === 0;
    }
});