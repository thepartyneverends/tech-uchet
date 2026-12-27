initPage(async role => {
    const {
        site,
        cabinets
    } = await fetchAPI('/sites/' + pageId);
    setPath(site);
    document.querySelector('h1').textContent = site.name + ' · Электрощиты';
    for (const item of cabinets) {
        const row = element('div', '', 'endpoint actions');
        row.append(link(item.name + ' · Открыть щит', pageUrl('cabinet', item.id)),
            element('span', 'Устройств: ' + item.count), element('span', item.errors ? '● Отклонений: ' + item.errors : item.count ? '● Норма' : 'Нет устройств', item.errors ? 'bad' : 'ok'));
        byId('cabinets').append(row);
    }
    if (role !== 'operator') addForm('cabinet', {
        site: pageId
    });
    if (role === 'admin') manage('site', site, '/');
});
