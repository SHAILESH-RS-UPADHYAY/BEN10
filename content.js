// content.js - DOM parsing and injection
console.log("BEN10 Content Script loaded.");

chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action === "extract_profile") {
        const profileData = document.body.innerText.substring(0, 500); // Basic extraction mock
        sendResponse({ data: profileData, success: true });
    }
});
