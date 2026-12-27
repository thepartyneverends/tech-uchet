byId('login').onsubmit = async event => {
    event.preventDefault();
    try {
        await fetchAPI('/auth/login', {
            method: 'POST',
            body: new FormData(event.currentTarget)
        });
        location.replace('/');
    } catch (error) {
        byId('error').textContent = error.message
    }
};
