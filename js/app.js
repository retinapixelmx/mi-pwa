// Registrar Service Worker con auto-actualización
if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('./sw.js')
      .then(registration => {
        console.log('SW registrado:', registration);
        
        // Verificar actualizaciones cada vez que se carga
        registration.update();
        
        // Auto-actualizar cuando hay nueva versión
        registration.addEventListener('updatefound', () => {
          const newWorker = registration.installing;
          newWorker.addEventListener('statechange', () => {
            if (newWorker.state === 'installed' && navigator.serviceWorker.controller) {
              window.location.reload();
            }
          });
        });
      })
      .catch(registrationError => {
        console.log('SW falló:', registrationError);
      });
  });
}

// Botón de instalación
let deferredPrompt;
const installBtn = document.getElementById('install-btn');

window.addEventListener('beforeinstallprompt', (e) => {
  e.preventDefault();
  deferredPrompt = e;
  installBtn.style.display = 'block';
});

installBtn.addEventListener('click', () => {
  installBtn.style.display = 'none';
  deferredPrompt.prompt();
  deferredPrompt.userChoice.then((choiceResult) => {
    deferredPrompt = null;
  });
});

// QR Scanner
const qrBtn = document.getElementById('qr-btn');
const qrReader = document.getElementById('qr-reader');
const video = document.getElementById('video');
const stopBtn = document.getElementById('stop-btn');
const result = document.getElementById('result');
let stream = null;

qrBtn.addEventListener('click', async () => {
  try {
    stream = await navigator.mediaDevices.getUserMedia({ 
      video: { facingMode: 'environment' } 
    });
    video.srcObject = stream;
    qrReader.style.display = 'block';
    qrBtn.style.display = 'none';
    scanQR();
  } catch (err) {
    result.innerHTML = 'Error: No se puede acceder a la cámara';
  }
});

stopBtn.addEventListener('click', () => {
  if (stream) {
    stream.getTracks().forEach(track => track.stop());
  }
  qrReader.style.display = 'none';
  qrBtn.style.display = 'block';
});

function scanQR() {
  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d');
  
  function scan() {
    if (video.readyState === video.HAVE_ENOUGH_DATA) {
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      ctx.drawImage(video, 0, 0);
      
      const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
      const code = jsQR(imageData.data, canvas.width, canvas.height);
      
      if (code) {
        registerQR(code.data);
        stopBtn.click();
        return;
      }
    }
    requestAnimationFrame(scan);
  }
  scan();
}

// Registrar QR en base de datos
function registerQR(qrData) {
  if (!currentUser) {
    result.innerHTML = 'Debe iniciar sesión para escanear QR';
    return;
  }
  
  navigator.geolocation.getCurrentPosition(
    (position) => {
      const record = {
        user_id: currentUser.id,
        qr: qrData,
        timestamp: new Date().toLocaleString(),
        latitude: position.coords.latitude,
        longitude: position.coords.longitude
      };
      saveToDatabase(record);
      result.innerHTML = `QR registrado: ${qrData}<br>Hora: ${record.timestamp}<br>Ubicación: ${record.latitude}, ${record.longitude}`;
    },
    (error) => {
      const record = {
        user_id: currentUser.id,
        qr: qrData,
        timestamp: new Date().toLocaleString(),
        location: 'Ubicación no disponible'
      };
      saveToDatabase(record);
      result.innerHTML = `QR registrado: ${qrData}<br>Hora: ${record.timestamp}<br>Ubicación: No disponible`;
    }
  );
}

// Guardar en base de datos centralizada
function saveToDatabase(record) {
  fetch('/api/qr', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(record)
  })
  .then(response => response.json())
  .then(data => console.log('QR guardado en servidor:', data))
  .catch(error => {
    console.error('Error guardando QR:', error);
    // Fallback a localStorage si falla el servidor
    let qrDatabase = JSON.parse(localStorage.getItem('qrDatabase') || '[]');
    qrDatabase.push(record);
    localStorage.setItem('qrDatabase', JSON.stringify(qrDatabase));
  });
}

// Ver base de datos centralizada
document.getElementById('view-db-btn').addEventListener('click', () => {
  fetch('/api/qr')
    .then(response => response.json())
    .then(qrDatabase => {
      if (qrDatabase.length === 0) {
        result.innerHTML = 'No hay registros guardados';
        return;
      }
      
      let html = '<h3>Registros QR (Servidor):</h3>';
      qrDatabase.forEach((record, index) => {
        html += `<div style="border: 1px solid #ccc; margin: 5px; padding: 10px;">
          <strong>${index + 1}.</strong> ${record.qr}<br>
          <small>Hora: ${record.timestamp}</small><br>
          <small>Ubicación: ${record.latitude ? record.latitude + ', ' + record.longitude : 'No disponible'}</small>
        </div>`;
      });
      result.innerHTML = html;
    })
    .catch(error => {
      console.error('Error obteniendo registros:', error);
      result.innerHTML = 'Error conectando al servidor';
    });
});

// Verificar autenticación al cargar
checkAuth();
if (currentUser) {
  document.getElementById('user-info').style.display = 'block';
  document.getElementById('user-name').textContent = currentUser.nombre;
}