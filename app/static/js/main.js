// app/static/js/main.js
// Общие функции для всех страниц

// Базовый URL API
const API_BASE = '/api/v1';
const byId = id => document.getElementById(id);
const pageId = Number(new URLSearchParams(location.search).get('id'));
const pageUrl = (page, id) => '/pages/' + page + '.html?id=' + id;

// Функция загрузки данных с API
async function fetchAPI(endpoint, options = {}) {
    const response = await fetch(API_BASE + endpoint, {
        cache: 'no-store',
        ...options
    });
    if (response.status === 401 && endpoint != '/auth/login') {
        location.replace('/pages/login.html');
        throw Error('Войдите в систему');
    }
    const data = await response.json();
    if (!response.ok) {
        const errors = {
            400: 'Недопустимый канал или действие',
            403: 'Недостаточно прав',
            404: 'Запись не найдена',
            409: 'Обновите страницу и повторите действие',
            422: 'Проверьте поля формы'
        };
        throw Error(typeof data.detail === 'string' && !['Forbidden', 'Bad Request', 'Conflict', 'Not Found'].includes(data.detail) ? data.detail : errors[response.status] || 'Ошибка сервера');
    }
    return data;
}

// Функция отображения уведомлений
function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = 'toast toast-' + type;
    toast.textContent = message;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 3500);
}

function element(tag, text = '', className = '') {
    const e = document.createElement(tag);
    e.textContent = text;
    e.className = className;
    return e;
}

function link(text, url) {
    const a = element('a', text);
    a.href = url;
    return a;
}

function setPath(site, cabinet) {
    const path = byId('path');
    path.hidden = false;
    path.append(link('Предприятие', '/'), ' / ', link(site.name, pageUrl('site', site.id)));
    if (cabinet) path.append(' / ', link(cabinet.name, pageUrl('cabinet', cabinet.id)));
}

function initPage(load) {
    document.addEventListener('DOMContentLoaded', async () => {
        try {
            const user = await fetchAPI('/auth/me');
            const logout = byId('logout');
            byId('current-role').textContent = user.name;
            logout.onclick = async () => {
                await fetchAPI('/auth/logout', {
                    method: 'POST'
                });
                location.replace('/pages/login.html')
            };
            const nav = Array.from(document.querySelectorAll('.nav-item'));
            (nav.find(item => item.pathname === location.pathname) || nav[0]).classList.add('active');
            await load(user.role);
            if (location.hash) byId(location.hash.slice(1))?.scrollIntoView({
                block: 'center'
            });
            const message = sessionStorage.getItem('notice');
            if (message) {
                showToast(message);
                sessionStorage.removeItem('notice')
            }
        } catch (error) {
            byId('error').textContent = error.message
        }
    });
}
window.addEventListener('pageshow', event => {
    if (event.persisted) location.reload()
});
