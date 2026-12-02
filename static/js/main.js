// Spendly client-side scripts.

// Demo video popup (landing page). The video URL lives in the
// data-video-url attribute of #demo-btn in templates/landing.html.
(function () {
    var btn = document.getElementById("demo-btn");
    var modal = document.getElementById("video-modal");
    var frame = document.getElementById("video-frame");
    if (!btn || !modal || !frame) return;

    function youtubeId(url) {
        var m = url.match(/(?:youtu\.be\/|v=|\/embed\/|\/shorts\/)([\w-]{11})/);
        return m ? m[1] : null;
    }

    function open() {
        var id = youtubeId(btn.dataset.videoUrl || "");
        if (!id) return;
        var iframe = document.createElement("iframe");
        iframe.src = "https://www.youtube.com/embed/" + id + "?autoplay=1&rel=0";
        iframe.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
        iframe.allowFullscreen = true;
        iframe.title = "Spendly demo video";
        frame.appendChild(iframe);
        modal.hidden = false;
        document.body.style.overflow = "hidden";
    }

    function close() {
        modal.hidden = true;
        frame.innerHTML = ""; // removing the iframe stops playback
        document.body.style.overflow = "";
        btn.focus();
    }

    btn.addEventListener("click", open);
    modal.addEventListener("click", function (e) {
        if (e.target.hasAttribute("data-close")) close();
    });
    document.addEventListener("keydown", function (e) {
        if (e.key === "Escape" && !modal.hidden) close();
    });
})();
