initPage(async () => {
    const items = await fetchAPI('/events/');
    byId('empty').hidden = items.length > 0;
    for (const item of items) {
        const row = document.querySelector('tbody').insertRow();
        row.insertCell().textContent = new Date(item.stamp).toLocaleString('ru-RU');
        row.insertCell().textContent = item.actor;
        row.insertCell().textContent = item.detail;
    }
});
