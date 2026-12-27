initPage(async () => {
    const data = await fetchAPI('/sites/');
    for (const key of ['sites', 'cabinets', 'devices', 'faults']) byId(key).textContent = data[key];
    byId('faults').classList.add(data.faults ? 'bad' : 'ok');
    byId('factory').innerHTML = data.drawing;
});
