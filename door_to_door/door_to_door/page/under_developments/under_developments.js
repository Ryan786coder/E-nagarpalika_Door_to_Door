


frappe.pages['under-developments'].on_page_load = function (wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Under Development',
		single_column: true
	});

	// Create the HTML content
	let htmlContent = `
        <div class="development-container">
            <div class="content">
                <h1>We're Working On It</h1>
                <p>This page is currently under development. Please check back later!</p>
                <div class="loader">
                    <div></div>
                    <div></div>
                    <div></div>
                    <div></div>
                </div>
            </div>
        </div>
    `;

	// Inject the HTML content into the page
	$(page.body).append(htmlContent);

	// Add CSS styles
	let css = `
        .development-container {
            text-align: center;
            background: #fff;
            padding: 20px 40px;
            box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
            border-radius: 10px;
            margin: 20px auto;
            max-width: 600px;
        }
        
        h1 {
            color: #333;
            margin-bottom: 20px;
        }
        
        p {
            color: #666;
            margin-bottom: 40px;
        }
        
        .loader {
            display: inline-block;
            position: relative;
            width: 80px;
            height: 80px;
        }
        
        .loader div {
            position: absolute;
            border: 4px solid #333;
            opacity: 1;
            border-radius: 50%;
            animation: loaderAnimation 1s cubic-bezier(0, 0.2, 0.8, 1) infinite;
        }
        
        .loader div:nth-child(2) {
            animation-delay: -0.5s;
        }
        
        @keyframes loaderAnimation {
            0% {
                top: 36px;
                left: 36px;
                width: 0;
                height: 0;
                opacity: 0;
            }
            100% {
                top: 0px;
                left: 0px;
                width: 72px;
                height: 72px;
                opacity: 1;
            }
        }
    `;

	// Inject the CSS styles into the page
	let styleSheet = document.createElement("style");
	styleSheet.type = "text/css";
	styleSheet.innerText = css;
	document.head.appendChild(styleSheet);

	console.log("Under Development page loaded");
};
