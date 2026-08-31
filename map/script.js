document.addEventListener('DOMContentLoaded', function() {
    const cityNameDisplay = document.querySelector('.show-city-name');
    const cities = document.querySelectorAll('.city');
    let selectedCity = null;

    // Create city labels
    cities.forEach(city => {
        const cityName = city.getAttribute('data-city-name');
        const bbox = city.getBBox();
        const label = document.createElementNS("http://www.w3.org/2000/svg", "text");
        label.setAttribute('x', bbox.x + bbox.width/2);
        label.setAttribute('y', bbox.y + bbox.height/2);
        label.setAttribute('text-anchor', 'middle');
        label.setAttribute('dominant-baseline', 'middle');
        label.setAttribute('class', 'city-label');
        label.textContent = cityName;
        city.parentNode.appendChild(label);
    });

    // Mouse move event for tooltip
    document.addEventListener('mousemove', function(e) {
        if (cityNameDisplay.classList.contains('show-city-name--active')) {
            cityNameDisplay.style.left = e.pageX + 10 + 'px';
            cityNameDisplay.style.top = e.pageY + 10 + 'px';
        }
    });

    // Mouse leave event
    document.addEventListener('mouseleave', function() {
        cityNameDisplay.classList.remove('show-city-name--active');
    });

    // City hover and click events
    cities.forEach(city => {
        city.addEventListener('mouseenter', function(e) {
            const cityName = this.getAttribute('data-city-name');
            cityNameDisplay.textContent = cityName;
            cityNameDisplay.classList.add('show-city-name--active');
            cityNameDisplay.style.left = e.pageX + 10 + 'px';
            cityNameDisplay.style.top = e.pageY + 10 + 'px';
        });

        city.addEventListener('mouseleave', function() {
            cityNameDisplay.classList.remove('show-city-name--active');
        });

        city.addEventListener('click', function() {
            const cityName = this.getAttribute('data-city-name');
            
            // Remove selection from previously selected city
            if (selectedCity) {
                selectedCity.classList.remove('selected');
            }
            
            // Add selection to clicked city
            this.classList.add('selected');
            selectedCity = this;
            
            // Send message to parent window
            window.parent.postMessage({
                type: 'citySelected',
                cityName: cityName
            }, '*');
        });
    });

    // Add keyboard navigation
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape' && selectedCity) {
            selectedCity.classList.remove('selected');
            selectedCity = null;
        }
    });
});