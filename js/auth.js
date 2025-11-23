// Autenticación de usuarios
let currentUser = JSON.parse(localStorage.getItem('currentUser')) || null;

// Registro de usuario
if (document.getElementById('register-form')) {
    document.getElementById('register-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const userData = {
            nombre: document.getElementById('nombre').value,
            apellido_paterno: document.getElementById('apellido_paterno').value,
            apellido_materno: document.getElementById('apellido_materno').value,
            email: document.getElementById('email').value,
            celular: document.getElementById('celular').value,
            password: document.getElementById('password').value
        };
        
        try {
            const response = await fetch('/api/register', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(userData)
            });
            
            const result = await response.json();
            
            if (result.status === 'success') {
                document.getElementById('message').innerHTML = 'Registro exitoso. <a href="login.html">Iniciar sesión</a>';
            } else {
                document.getElementById('message').innerHTML = result.message;
            }
        } catch (error) {
            document.getElementById('message').innerHTML = 'Error de conexión';
        }
    });
}

// Login de usuario
if (document.getElementById('login-form')) {
    document.getElementById('login-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const loginData = {
            email: document.getElementById('email').value,
            password: document.getElementById('password').value
        };
        
        try {
            const response = await fetch('/api/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(loginData)
            });
            
            const result = await response.json();
            
            if (result.status === 'success') {
                currentUser = {
                    id: result.user_id,
                    nombre: result.nombre,
                    biometric_enabled: result.biometric_enabled
                };
                localStorage.setItem('currentUser', JSON.stringify(currentUser));
                
                // Configurar huella dactilar si está disponible
                if (result.biometric_enabled) {
                    document.getElementById('biometric-btn').style.display = 'block';
                }
                
                // Preguntar si quiere registrar huella dactilar
                if (!result.biometric_enabled && navigator.credentials && window.PublicKeyCredential) {
                    if (confirm('¿Desea registrar su huella dactilar para futuros inicios de sesión?')) {
                        registerBiometric(result.user_id);
                    } else {
                        window.location.href = 'index.html';
                    }
                } else {
                    window.location.href = 'index.html';
                }
            } else {
                document.getElementById('message').innerHTML = result.message;
            }
        } catch (error) {
            document.getElementById('message').innerHTML = 'Error de conexión';
        }
    });
    
    // Autenticación biométrica
    document.getElementById('biometric-btn').addEventListener('click', async () => {
        if (navigator.credentials && window.PublicKeyCredential) {
            try {
                const credential = await navigator.credentials.get({
                    publicKey: {
                        challenge: new Uint8Array(32),
                        allowCredentials: [],
                        userVerification: 'required'
                    }
                });
                
                if (credential) {
                    // Verificar credencial con el servidor
                    const response = await fetch('/api/biometric-login', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ 
                            credential_id: btoa(String.fromCharCode(...new Uint8Array(credential.rawId)))
                        })
                    });
                    
                    const result = await response.json();
                    
                    if (result.status === 'success') {
                        currentUser = {
                            id: result.user_id,
                            nombre: result.nombre,
                            biometric_enabled: true
                        };
                        localStorage.setItem('currentUser', JSON.stringify(currentUser));
                        window.location.href = 'index.html';
                    } else {
                        document.getElementById('message').innerHTML = 'Huella dactilar no reconocida';
                    }
                }
            } catch (error) {
                document.getElementById('message').innerHTML = 'Error de autenticación biométrica o cancelado';
            }
        } else {
            document.getElementById('message').innerHTML = 'Autenticación biométrica no disponible en este dispositivo';
        }
    });
}

// Verificar si el usuario está logueado
function checkAuth() {
    if (!currentUser && !window.location.pathname.includes('login.html') && !window.location.pathname.includes('register.html')) {
        window.location.href = 'login.html';
    }
}

// Registrar huella dactilar
async function registerBiometric(userId) {
    try {
        const credential = await navigator.credentials.create({
            publicKey: {
                challenge: new Uint8Array(32),
                rp: {
                    name: "Mi PWA",
                    id: "localhost"
                },
                user: {
                    id: new TextEncoder().encode(userId.toString()),
                    name: currentUser.email || 'user@example.com',
                    displayName: currentUser.nombre || 'Usuario'
                },
                pubKeyCredParams: [{
                    type: "public-key",
                    alg: -7
                }],
                authenticatorSelection: {
                    authenticatorAttachment: "platform",
                    userVerification: "required"
                },
                timeout: 60000,
                attestation: "direct"
            }
        });
        
        if (credential) {
            // Guardar en servidor que el usuario tiene biométrica habilitada
            const response = await fetch('/api/enable-biometric', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ 
                    user_id: userId,
                    credential_id: btoa(String.fromCharCode(...new Uint8Array(credential.rawId)))
                })
            });
            
            if (response.ok) {
                alert('Huella dactilar registrada exitosamente');
                currentUser.biometric_enabled = true;
                localStorage.setItem('currentUser', JSON.stringify(currentUser));
            }
        }
        
        window.location.href = 'index.html';
    } catch (error) {
        console.error('Error registrando biométrica:', error);
        alert('Error al registrar huella dactilar');
        window.location.href = 'index.html';
    }
}

// Logout
function logout() {
    localStorage.removeItem('currentUser');
    currentUser = null;
    window.location.href = 'login.html';
}