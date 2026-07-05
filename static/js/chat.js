/**
 * chat.js
 * -------
 * Handles the one-to-one chat window:
 *   - Loads decrypted chat history via REST API on page load
 *   - Establishes a Socket.IO connection for real-time delivery
 *   - Sends new messages (plaintext travels only over the authenticated
 *     socket connection; the server encrypts with AES before storage)
 *   - Renders message bubbles, auto-scrolls, shows typing indicator
 *   - Tracks the peer's online/offline presence live
 *
 * Relies on globals defined inline in chat.html:
 *   CURRENT_USER_ID, CURRENT_USERNAME, OTHER_USER_ID, OTHER_USERNAME, MESSAGES_API_URL
 */

(function () {
  const container = document.getElementById("chat-page-container");
  const CURRENT_USER_ID = parseInt(container.getAttribute("data-current-user-id"), 10);
  const CURRENT_USERNAME = container.getAttribute("data-current-username");
  const OTHER_USER_ID = parseInt(container.getAttribute("data-other-user-id"), 10);
  const OTHER_USERNAME = container.getAttribute("data-other-username");
  const MESSAGES_API_URL = container.getAttribute("data-messages-api-url");

  const chatWindow = document.getElementById("chat-window");
  const loadingState = document.getElementById("loading-state");
  const messageInput = document.getElementById("message-input");
  const sendBtn = document.getElementById("send-btn");
  const typingIndicator = document.getElementById("typing-indicator");
  const typingText = document.getElementById("typing-text");
  const peerPresenceDot = document.getElementById("peer-presence-dot");
  const peerStatusText = document.getElementById("peer-status-text");

  let typingTimeout = null;
  let isCurrentlyTyping = false;

  // -------------------------------------------------------------------
  // Utility: escape HTML to prevent XSS when injecting message text.
  // Even though the server already encrypts/decrypts safely, the browser
  // must never interpret message content as HTML.
  // -------------------------------------------------------------------
  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
  }

  function scrollToBottom() {
    chatWindow.scrollTop = chatWindow.scrollHeight;
  }

  function renderMessage(msg) {
    const isOwn = msg.is_own !== undefined ? msg.is_own : (msg.sender_id === CURRENT_USER_ID);
    const row = document.createElement("div");
    row.className = "msg-row" + (isOwn ? " own" : "");

    const bubble = document.createElement("div");
    bubble.className = "msg-bubble";
    bubble.innerHTML = `${escapeHtml(msg.message)}<span class="msg-time">${formatTime(msg.timestamp)}</span>`;

    row.appendChild(bubble);
    chatWindow.appendChild(row);
  }

  function formatTime(timestampStr) {
    // timestampStr format: "YYYY-MM-DD HH:MM:SS" (UTC, from server)
    const parts = timestampStr.split(" ");
    return parts[1] ? parts[1].slice(0, 5) : timestampStr;
  }

  // -------------------------------------------------------------------
  // Load chat history (already decrypted server-side, sent over HTTPS/HTTP
  // to the authenticated session only)
  // -------------------------------------------------------------------
  function loadHistory() {
    fetch(MESSAGES_API_URL)
      .then((res) => res.json())
      .then((data) => {
        loadingState.remove();
        if (!data.success) return;

        if (data.messages.length === 0) {
          const empty = document.createElement("div");
          empty.className = "empty-state";
          empty.innerHTML = '<i class="bi bi-chat-heart d-block mb-1" style="font-size:1.3rem;"></i>No messages yet. Say hello!';
          chatWindow.appendChild(empty);
        } else {
          data.messages.forEach(renderMessage);
        }
        scrollToBottom();
      })
      .catch((err) => {
        console.error("Failed to load chat history:", err);
        loadingState.innerHTML = '<span style="color:var(--danger);">Failed to load messages.</span>';
      });
  }

  // -------------------------------------------------------------------
  // Socket.IO setup
  // -------------------------------------------------------------------
  const socket = io();

  socket.on("connect", () => {
    socket.emit("join", { user_id: CURRENT_USER_ID });
  });

  socket.on("receive_message", (msg) => {
    // Only render if this message belongs to the conversation currently open
    const belongsHere =
      (msg.sender_id === CURRENT_USER_ID && msg.receiver_id === OTHER_USER_ID) ||
      (msg.sender_id === OTHER_USER_ID && msg.receiver_id === CURRENT_USER_ID);

    if (belongsHere) {
      // Remove "no messages yet" placeholder if present
      const emptyState = chatWindow.querySelector(".empty-state");
      if (emptyState) emptyState.remove();

      renderMessage({ ...msg, is_own: msg.sender_id === CURRENT_USER_ID });
      scrollToBottom();
    }
  });

  socket.on("user_status_changed", (data) => {
    if (data.user_id === OTHER_USER_ID) {
      if (data.is_online) {
        peerPresenceDot.classList.add("online");
        peerStatusText.textContent = "Online";
      } else {
        peerPresenceDot.classList.remove("online");
        peerStatusText.textContent = "Offline";
      }
    }
  });

  socket.on("typing", (data) => {
    if (data.user_id === OTHER_USER_ID) {
      typingText.textContent = `${OTHER_USERNAME} is typing`;
      typingIndicator.classList.add("active");
    }
  });

  socket.on("stop_typing", (data) => {
    if (data.user_id === OTHER_USER_ID) {
      typingIndicator.classList.remove("active");
    }
  });

  socket.on("error", (data) => {
    console.error("Socket error:", data.message);
  });

  // -------------------------------------------------------------------
  // Sending messages
  // -------------------------------------------------------------------
  function sendMessage() {
    const text = messageInput.value.trim();
    if (!text) return;

    socket.emit("send_message", {
      receiver_id: OTHER_USER_ID,
      message: text,
    });

    messageInput.value = "";
    autoResizeTextarea();
    stopTyping();
  }

  sendBtn.addEventListener("click", sendMessage);

  messageInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });

  // -------------------------------------------------------------------
  // Typing indicator (outgoing)
  // -------------------------------------------------------------------
  function startTyping() {
    if (!isCurrentlyTyping) {
      isCurrentlyTyping = true;
      socket.emit("typing", { receiver_id: OTHER_USER_ID });
    }
    clearTimeout(typingTimeout);
    typingTimeout = setTimeout(stopTyping, 2000);
  }

  function stopTyping() {
    if (isCurrentlyTyping) {
      isCurrentlyTyping = false;
      socket.emit("stop_typing", { receiver_id: OTHER_USER_ID });
    }
    clearTimeout(typingTimeout);
  }

  messageInput.addEventListener("input", () => {
    startTyping();
    autoResizeTextarea();
  });

  function autoResizeTextarea() {
    messageInput.style.height = "auto";
    messageInput.style.height = Math.min(messageInput.scrollHeight, 120) + "px";
  }

  // -------------------------------------------------------------------
  // Init
  // -------------------------------------------------------------------
  loadHistory();
  messageInput.focus();
})();
