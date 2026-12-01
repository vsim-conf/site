/*
 * VSIM site script (template from 2027 on). Year-specific values live in index.html:
 *   <div id="countdown" data-until="YYYY-MM-DDTHH:MM:SS">  - conference start (local time)
 */
jQuery(document).ready(function ($) {
	'use strict';

	// SMOOTH SCROLL
	smoothScroll.init({ speed: 500, easing: 'easeInOutCubic', updateURL: false });

	// COUNTDOWN - shows zeros once the date has passed (archived years)
	var $cd = $('#countdown');
	if ($cd.length) {
		// data-until="2027-09-03T09:00:00+03:00" (offset optional; without it the visitor's local time is used)
		var m = String($cd.data('until') || '').match(/(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2})(?::(\d{2}))?)?\s*(?:([+-])(\d{2}):?(\d{2}))?/);
		var until = new Date();
		if (m) {
			var utc = Date.UTC(+m[1], +m[2] - 1, +m[3], +(m[4] || 0), +(m[5] || 0), +(m[6] || 0));
			if (m[7]) {
				var off = (+m[8] * 60 + +m[9]) * (m[7] === '-' ? -1 : 1);
				until = new Date(utc - off * 60000);
			} else {
				until = new Date(+m[1], +m[2] - 1, +m[3], +(m[4] || 0), +(m[5] || 0), +(m[6] || 0));
			}
		}
		$cd.countdown({ until: until, format: 'DHMS' });
	}

	// MILESTONE COUNTERS
	$('.timer').countTo();

	// POPUPS
	$('.organizer-detail').magnificPopup({ type: 'ajax' });
	$('.image-link').magnificPopup({ type: 'image' });

	// PROGRAM: day tabs + timetable carousels kept in sync
	var timetable = $('#program-timetable');
	var days = $('#program-days');

	function syncPosition() {
		var current = this.currentItem;
		days.find('.owl-item').removeClass('synced').eq(current).addClass('synced');
		if (days.data('owlCarousel') !== undefined) { center(current); }
	}

	function center(number) {
		var visible = days.data('owlCarousel').owl.visibleItems;
		var found = visible.indexOf(number) !== -1;
		if (!found) {
			if (number > visible[visible.length - 1]) {
				days.trigger('owl.goTo', number - visible.length + 2);
			} else {
				days.trigger('owl.goTo', Math.max(number - 1, 0));
			}
		} else if (number === visible[visible.length - 1]) {
			days.trigger('owl.goTo', visible[1]);
		} else if (number === visible[0]) {
			days.trigger('owl.goTo', number - 1);
		}
	}

	timetable.owlCarousel({
		singleItem: true, slideSpeed: 1000, navigation: false, pagination: false,
		afterAction: syncPosition, responsiveRefreshRate: 200
	});
	days.owlCarousel({
		items: 7, itemsMobile: [479, 5], pagination: false, responsiveRefreshRate: 100,
		afterInit: function (el) { el.find('.owl-item').eq(0).addClass('synced'); }
	});
	days.on('click', '.owl-item', function (e) {
		e.preventDefault();
		timetable.trigger('owl.goTo', $(this).data('owlItem'));
	});

	// GALLERY CAROUSEL (if used)
	$('.gallery').owlCarousel({
		itemsCustom: [[0, 2], [450, 2], [600, 4], [700, 4], [1000, 4], [1200, 4], [1600, 4]],
		navigation: true,
		navigationText: ['<i class="fa fa-4x fa-chevron-circle-left"></i>', '<i class="fa fa-4x fa-chevron-circle-right"></i>']
	});

	// COMMITTEE CAROUSEL
	$('#committee-carousel').owlCarousel({
		pagination: false, slideSpeed: 300, paginationSpeed: 400, singleItem: true, navigation: true,
		navigationText: ['<i class="fa fa-3x fa-chevron-circle-left"></i>', '<i class="fa fa-3x fa-chevron-circle-right"></i>']
	});

	// FIX HOVER EFFECT ON IOS DEVICES
	document.addEventListener('touchstart', function () {}, true);
});

$(window).load(function () {
	$(window).stellar({ horizontalScrolling: false });       // parallax header
	$('#preload').delay(350).fadeOut('slow');                 // preloader
	$(window).scroll(function () {                            // navbar background on scroll
		$('.navbar-fixed-top').toggleClass('top-nav-collapse', $('.navbar').offset().top > 50);
	});
});
