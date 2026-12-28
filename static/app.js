const monthSelect = document.getElementById("month");
const yearInput = document.getElementById("year");
const form = document.getElementById("transaction-form");
const categoryForm = document.getElementById("category-form");
const categorySelect = document.getElementById("category");
const filterSelect = document.getElementById("filter");
const fromInput = document.getElementById("from");
const toInput = document.getElementById("to");
const message = document.getElementById("message");

let editId = null;

// own list, because <input type="month"> uses the language of the browser
const months = ["January", "February", "March", "April", "May", "June", "July",
    "August", "September", "October", "November", "December"];

function getMonth() {
    return yearInput.value + "-" + monthSelect.value;
}

function showError(text) {
    message.textContent = text;
    message.hidden = false;
}

async function sendRequest(url, method, data) {
    message.hidden = true;
    const response = await fetch(url, {
        method: method,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data)
    });
    if (response.status == 204) {
        return true;
    }
    const result = await response.json();
    if (!response.ok) {
        showError(result.error);
        return false;
    }
    return true;
}

function addButton(parent, text, onClick) {
    const button = document.createElement("button");
    button.textContent = text;
    button.className = "small";
    button.onclick = onClick;
    parent.appendChild(button);
}

async function loadSummary() {
    const response = await fetch("/api/summary?month=" + getMonth());
    const summary = await response.json();
    if (!response.ok) {
        showError(summary.error);
        return;
    }

    document.getElementById("income").textContent = summary.income.toFixed(2) + " PLN";
    document.getElementById("expenses").textContent = summary.expenses.toFixed(2) + " PLN";
    document.getElementById("balance").textContent = summary.balance.toFixed(2) + " PLN";

    const list = document.getElementById("categories");
    const oldCategory = categorySelect.value;
    const oldFilter = filterSelect.value;
    list.innerHTML = "";
    categorySelect.innerHTML = "";
    filterSelect.innerHTML = "<option value=''>all categories</option>";

    for (const category of summary.categories) {
        categorySelect.add(new Option(category.name, category.id));
        filterSelect.add(new Option(category.name, category.id));

        const li = document.createElement("li");
        li.textContent = category.name + " (" + category.type + "): " + category.total.toFixed(2);
        if (category.monthly_limit) {
            li.textContent += " / " + category.monthly_limit.toFixed(2);
        }
        li.textContent += " PLN ";
        if (category.over_limit) {
            li.textContent += "- limit exceeded! ";
            li.className = "over";
        }
        if (category.type == "expense") {
            addButton(li, "Limit", () => changeLimit(category));
        }
        addButton(li, "Delete", () => deleteCategory(category.id));
        list.appendChild(li);
    }

    // keep what was selected before
    if (oldCategory) categorySelect.value = oldCategory;
    filterSelect.value = oldFilter;
}

async function loadTransactions() {
    let url = "/api/transactions?category_id=" + filterSelect.value;
    if (fromInput.value || toInput.value) {
        // the date range is used instead of the month, so it can cover several months
        url += "&from=" + fromInput.value + "&to=" + toInput.value;
    } else {
        url += "&month=" + getMonth();
    }
    const response = await fetch(url);
    const transactions = await response.json();
    if (!response.ok) {
        showError(transactions.error);
        return;
    }

    const table = document.getElementById("transactions");
    table.innerHTML = "";
    for (const transaction of transactions) {
        const row = table.insertRow();
        row.insertCell().textContent = transaction.date;
        row.insertCell().textContent = transaction.category;
        row.insertCell().textContent = transaction.description;

        const amount = row.insertCell();
        amount.className = transaction.type;
        if (transaction.type == "income") {
            amount.textContent = "+" + transaction.amount.toFixed(2);
        } else {
            amount.textContent = "-" + transaction.amount.toFixed(2);
        }

        const buttons = row.insertCell();
        addButton(buttons, "Edit", () => startEdit(transaction));
        addButton(buttons, "Delete", () => deleteTransaction(transaction.id));
    }
}

async function loadAll() {
    await loadSummary();
    await loadTransactions();
}

function startEdit(transaction) {
    editId = transaction.id;
    document.getElementById("amount").value = transaction.amount;
    document.getElementById("date").value = transaction.date;
    document.getElementById("description").value = transaction.description;
    categorySelect.value = transaction.category_id;
    document.getElementById("save").textContent = "Save changes";
}

form.onsubmit = async function (event) {
    event.preventDefault();
    const data = {
        amount: document.getElementById("amount").value,
        date: document.getElementById("date").value,
        description: document.getElementById("description").value,
        category_id: categorySelect.value
    };

    let ok;
    if (editId == null) {
        ok = await sendRequest("/api/transactions", "POST", data);
    } else {
        ok = await sendRequest("/api/transactions/" + editId, "PUT", data);
    }
    if (ok) {
        editId = null;
        form.reset();
        document.getElementById("save").textContent = "Add";
        loadAll();
    }
};

async function deleteTransaction(id) {
    if (confirm("Delete this transaction?")) {
        await sendRequest("/api/transactions/" + id, "DELETE");
        if (editId == id) {
            editId = null;
            form.reset();
            document.getElementById("save").textContent = "Add";
        }
        loadAll();
    }
}

categoryForm.onsubmit = async function (event) {
    event.preventDefault();
    const ok = await sendRequest("/api/categories", "POST", {
        name: document.getElementById("category-name").value,
        type: document.getElementById("category-type").value,
        monthly_limit: document.getElementById("category-limit").value
    });
    if (ok) {
        categoryForm.reset();
        loadAll();
    }
};

async function changeLimit(category) {
    const limit = prompt("New limit for " + category.name + " (empty = no limit)");
    if (limit != null) {
        await sendRequest("/api/categories/" + category.id, "PUT", { monthly_limit: limit });
        loadAll();
    }
}

async function deleteCategory(id) {
    if (confirm("Delete this category?")) {
        await sendRequest("/api/categories/" + id, "DELETE");
        loadAll();
    }
}

// hide the old error message and load again
function reload() {
    message.hidden = true;
    loadAll();
}

monthSelect.onchange = reload;
yearInput.onchange = reload;
filterSelect.onchange = reload;
fromInput.onchange = reload;
toInput.onchange = reload;

for (let i = 0; i < months.length; i++) {
    monthSelect.add(new Option(months[i], String(i + 1).padStart(2, "0")));
}

// current month
const now = new Date();
monthSelect.value = String(now.getMonth() + 1).padStart(2, "0");
yearInput.value = now.getFullYear();
loadAll();
