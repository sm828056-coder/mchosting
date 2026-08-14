const yesBtn = document.getElementById("yesBtn");
const noBtn = document.getElementById("noBtn");
const response = document.getElementById("response");
const buttons = document.querySelector(".buttons");

let noClickCount = 0;

function moveNoButton() {
  const btnWidth = noBtn.offsetWidth || 120;
  const btnHeight = noBtn.offsetHeight || 52;
  const areaWidth = buttons.clientWidth;
  const areaHeight = buttons.clientHeight;

  const maxLeft = Math.max(0, areaWidth - btnWidth - 10);
  const maxTop = Math.max(0, areaHeight - btnHeight - 10);

  const left = Math.random() * maxLeft;
  const top = Math.random() * maxTop;

  noBtn.style.left = `${left}px`;
  noBtn.style.top = `${top}px`;
  noBtn.style.transform = "translate(0, 0)";
}

yesBtn.addEventListener("click", () => {
  response.classList.remove("hidden");
  response.textContent = "YAY! I love you so much 💞";
  noBtn.style.display = "none";

  setTimeout(() => {
    window.location.href = "thank-you.html";
  }, 900);
});

noBtn.addEventListener("mouseenter", () => {
  moveNoButton();
});

noBtn.addEventListener("mousemove", () => {
  moveNoButton();
});

noBtn.addEventListener("click", (event) => {
  event.preventDefault();
  event.stopPropagation();
  noClickCount += 1;
  moveNoButton();

  if (noClickCount >= 4) {
    response.classList.remove("hidden");
    response.textContent = "You can't escape the truth 😌";
    noBtn.textContent = "Okay fine, yes 💗";
    noBtn.disabled = true;
    noBtn.style.cursor = "default";
    noBtn.style.opacity = "0.7";
  }
});

window.addEventListener("resize", moveNoButton);
window.addEventListener("load", moveNoButton);
