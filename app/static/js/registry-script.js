initPage(async () => {
    const items = await fetchAPI('/devices/');
    const table = document.querySelector('tbody');
    for (const item of items) {
        const row = table.insertRow();
        row.insertCell().append(link(item.inventory, pageUrl('device', item.id)));
        for (const key of ['name', 'site', 'cabinet', 'fault']) row.insertCell().textContent = item[key];
        row.lastChild.className = item.fault === 'Норма' ? 'ok' : item.fault === 'Предупреждение' ? 'warning' : 'bad';
    }

    function search() {
        const term = byId('search').value.toLowerCase().trim();
        for (const row of table.rows) row.hidden = !row.textContent.toLowerCase().includes(term);
        byId('empty').hidden = !!table.querySelector('tr:not([hidden])');
    }
    byId('search').oninput = search;
    search();
});
