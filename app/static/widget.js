(function () {
  'use strict';

  // Find script element and extract widget ID
  const scripts = document.getElementsByTagName('script');
  let currentScript = document.currentScript;
  if (!currentScript && scripts.length > 0) {
    currentScript = scripts[scripts.length - 1];
  }

  let widgetId = currentScript ? currentScript.getAttribute('data-widget-id') : null;
  if (!widgetId && currentScript && currentScript.src) {
    const url = new URL(currentScript.src);
    widgetId = url.searchParams.get('id');
  }

  if (!widgetId) {
    console.error('[FlyRank Widget] Missing data-widget-id attribute on script tag.');
    return;
  }

  // Derive API base URL from script source
  let baseUrl = '';
  if (currentScript && currentScript.src) {
    const scriptUrl = new URL(currentScript.src);
    baseUrl = scriptUrl.origin;
  } else {
    baseUrl = window.location.origin;
  }

  const configUrl = `${baseUrl}/api/v1/public/widgets/${widgetId}/config`;
  const submitUrl = `${baseUrl}/api/v1/public/widgets/${widgetId}/submissions`;

  // Fetch widget configuration and render inside Shadow DOM
  fetch(configUrl)
    .then(res => {
      if (!res.ok) throw new Error(`Widget config load failed (${res.status})`);
      return res.json();
    })
    .then(config => renderWidget(config))
    .catch(err => console.error('[FlyRank Widget] Error:', err));

  function renderWidget(config) {
    // Create host element
    const hostDiv = document.createElement('div');
    hostDiv.className = 'flyrank-widget-container';
    
    // Attach Shadow DOM for style encapsulation
    const shadow = hostDiv.attachShadow({ mode: 'open' });

    // Internal scoped CSS
    const style = document.createElement('style');
    style.textContent = `
      :host {
        display: block;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        max-width: 440px;
        margin: 20px auto;
      }
      .widget-card {
        background: #0f172a;
        color: #f8fafc;
        border: 1px solid #1e293b;
        border-radius: 12px;
        padding: 24px;
        box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.5), 0 8px 10px -6px rgba(0, 0, 0, 0.4);
        transition: all 0.3s ease;
      }
      .widget-title {
        font-size: 1.25rem;
        font-weight: 700;
        margin: 0 0 8px 0;
        color: #38bdf8;
      }
      .widget-desc {
        font-size: 0.875rem;
        color: #94a3b8;
        margin: 0 0 18px 0;
        line-height: 1.4;
      }
      .form-group {
        margin-bottom: 14px;
      }
      label {
        display: block;
        font-size: 0.8rem;
        font-weight: 600;
        margin-bottom: 6px;
        color: #cbd5e1;
        text-transform: uppercase;
        letter-spacing: 0.05em;
      }
      input, textarea, select {
        width: 100%;
        box-sizing: border-box;
        padding: 10px 14px;
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 6px;
        color: #f8fafc;
        font-size: 0.95rem;
        outline: none;
        transition: border-color 0.2s, box-shadow 0.2s;
      }
      input:focus, textarea:focus, select:focus {
        border-color: #38bdf8;
        box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.2);
      }
      /* Honeypot field - visually hidden */
      .hp-field {
        display: none !important;
        visibility: hidden !important;
        position: absolute !important;
        left: -9999px !important;
      }
      .submit-btn {
        width: 100%;
        background: linear-gradient(135deg, #0284c7 0%, #0369a1 100%);
        color: #ffffff;
        font-weight: 600;
        font-size: 0.95rem;
        padding: 12px;
        border: none;
        border-radius: 6px;
        cursor: pointer;
        transition: background 0.2s, transform 0.1s;
      }
      .submit-btn:hover {
        background: linear-gradient(135deg, #0369a1 0%, #075985 100%);
      }
      .submit-btn:active {
        transform: scale(0.98);
      }
      .status-msg {
        margin-top: 14px;
        padding: 10px;
        border-radius: 6px;
        font-size: 0.875rem;
        display: none;
      }
      .status-success {
        display: block;
        background: #064e3b;
        color: #6ee7b7;
        border: 1px solid #047857;
      }
      .status-error {
        display: block;
        background: #7f1d1d;
        color: #fca5a5;
        border: 1px solid #b91c1c;
      }
    `;

    // Form markup construction
    const card = document.createElement('div');
    card.className = 'widget-card';

    let fieldsHtml = '';
    (config.fields || []).forEach(f => {
      fieldsHtml += `
        <div class="form-group">
          <label for="field_${f.name}">${f.label}${f.required ? ' *' : ''}</label>
          <input type="${f.type || 'text'}" id="field_${f.name}" name="${f.name}" ${f.required ? 'required' : ''} placeholder="Enter your ${f.label.toLowerCase()}">
        </div>
      `;
    });

    card.innerHTML = `
      <h3 class="widget-title">${config.title || 'Lead Capture'}</h3>
      ${config.description ? `<p class="widget-desc">${config.description}</p>` : ''}
      <form id="widget-form">
        ${fieldsHtml}
        <!-- Honeypot spam defense field -->
        <input type="text" name="website_hp" class="hp-field" tabindex="-1" autocomplete="off">
        <button type="submit" class="submit-btn">${config.button_text || 'Submit'}</button>
      </form>
      <div id="status-box" class="status-msg"></div>
    `;

    shadow.appendChild(style);
    shadow.appendChild(card);

    // Insert widget where current script tag is, or body
    if (currentScript && currentScript.parentNode) {
      currentScript.parentNode.insertBefore(hostDiv, currentScript.nextSibling);
    } else {
      document.body.appendChild(hostDiv);
    }

    // Form submission listener
    const form = shadow.querySelector('#widget-form');
    const statusBox = shadow.querySelector('#status-box');

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      statusBox.className = 'status-msg';
      statusBox.style.display = 'none';

      const formData = new FormData(form);
      const payloadData = {};
      let honeypotValue = '';

      formData.forEach((value, key) => {
        if (key === 'website_hp') {
          honeypotValue = value;
        } else {
          payloadData[key] = value;
        }
      });

      const body = {
        data: payloadData,
        website_hp: honeypotValue
      };

      fetch(submitUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(body)
      })
        .then(async res => {
          const data = await res.json();
          if (!res.ok) {
            throw new Error(data.detail || `Submission failed (${res.status})`);
          }
          return data;
        })
        .then(resData => {
          statusBox.textContent = '✓ Thank you! Your submission was recorded successfully.';
          statusBox.className = 'status-msg status-success';
          form.reset();
        })
        .catch(err => {
          statusBox.textContent = `✕ Error: ${err.message}`;
          statusBox.className = 'status-msg status-error';
        });
    });
  }
})();
