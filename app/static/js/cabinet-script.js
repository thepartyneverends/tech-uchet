initPage(async role => {
    const data = await fetchAPI('/cabinets/' + pageId);
    const {
        site,
        cabinet,
        chain,
        free,
        power
    } = data;
    setPath(site, cabinet);
    document.querySelector('h1').textContent = cabinet.name + ' · Устройства';
    byId('rail').innerHTML = data.drawing;
    byId('chain-info').textContent = 'В цепочке ' + chain.length + ' из ' + (chain.length + free.length) + '. Вход в порт 1, выход из порта 2. Блок питания завершает цепочку.';

    function change(item, op, after) {
        save('/ethernet/', {
            cabinet: pageId,
            id: item.id,
            op,
            after
        }, pageUrl('cabinet', pageId) + '#lan');
    }
    for (const item of free) {
        const row = element('div', '', 'row endpoint');
        row.append(element('b', item.inventory + ' · ' + item.name));
        const supply = power.includes(item.name);
        if (role === 'operator') row.append('Без подключения');
        else if (supply && power.includes(chain.at(-1)?.name)) row.append('Сначала отключите блок питания в конце цепочки.');
        else {
            const select = element('select');
            if (!supply || !chain.length) select.add(new Option('На вводе Ethernet', '0'));
            for (const node of chain) {
                if (power.includes(node.name) || (supply && node !== chain.at(-1))) continue;
                select.add(new Option('После ' + node.inventory + ' · ' + node.name, node.id));
            }
            select.selectedIndex = select.options.length - 1;
            row.append(select, button('Подключить Ethernet', () => change(item, 'connect', Number(select.value))));
        }
        byId('free').append(row);
    }
    chain.forEach((item, i) => {
        const row = element('div', (i + 1) + '. ' + item.inventory + ' · ' + item.name, 'actions endpoint');
        if (role === 'admin') row.append(button('Отключить', () => {
            if (confirm('Отключить устройство от Ethernet?')) change(item, 'disconnect')
        }, 'danger'));
        byId('chain').append(row);
    });
    if (role !== 'operator') addForm('device', {
        cabinet: pageId
    }, await fetchAPI('/devices/models'));
    if (role === 'admin') manage('cabinet', cabinet, pageUrl('site', site.id));
});
