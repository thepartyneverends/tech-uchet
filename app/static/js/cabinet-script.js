initPage(async role => {
    const data = await fetchAPI('/cabinets/' + pageId);
    const {site, cabinet} = data;
    setPath(site, cabinet);
    document.querySelector('h1').textContent = cabinet.name + ' · Устройства';
    byId('rail').innerHTML = data.drawing;
    if (role !== 'operator') addForm('device', {
        cabinet: pageId
    }, await fetchAPI('/devices/models'));
    if (role === 'admin') manage('cabinet', cabinet, pageUrl('site', site.id));
});
