const scan = document.getElementById('scan');
const consent = document.getElementById('consent');
const results = document.getElementById('results');
const resultName = document.getElementById('resultName');
const nameInput = document.getElementById('name');

function updateButton() {
  scan.disabled = !consent.checked;
}

consent.addEventListener('change', updateButton);
updateButton();

scan.addEventListener('click', () => {
  const displayName = nameInput.value.trim() || 'Sample profile';
  resultName.textContent = displayName;
  results.classList.remove('hidden');
  results.scrollIntoView({ behavior: 'smooth', block: 'start' });
});
