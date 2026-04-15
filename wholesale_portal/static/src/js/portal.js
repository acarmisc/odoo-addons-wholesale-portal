odoo.define('wholesale_portal.portal', function (require) {
    'use strict';

    var publicWidget = require('web.public.widget');
    var core = require('web.core');

    publicWidget.registry.wholesalePortal = publicWidget.extend({
        selector: '#order-form, #submit-orders-form',
        events: {
            'click #add-line-btn': 'addLine',
            'input .product-search': 'onProductSearch',
            'change .quantity-input': 'updateSubtotal',
            'change .price-input': 'updateSubtotal',
            'click .remove-line-btn': 'removeLine',
            'click #select-all': 'toggleSelectAll',
            'change .order-checkbox': 'updateSubmitButton',
            'submit form': 'beforeSubmit',
            'click .product-option': 'selectProduct',
        },

        init: function () {
            this.lineCounter = 0;
            this.products = [];
            this._super.apply(this, arguments);
        },

        start: function () {
            var def = this._super.apply(this, arguments);

            if (this.$el.attr('id') === 'order-form') {
                this.loadProducts();
                this.addLine();
            }

            if (this.$el.attr('id') === 'submit-orders-form') {
                this.updateSubmitButton();
            }

            return def;
        },

        loadProducts: function () {
            var self = this;
            var $ = $ || window.$;
            
            $.get('/my/products/search', { query: '', limit: 100 }, function (data) {
                self.products = data;
            });
        },

        onProductSearch: function (e) {
            var self = this;
            var $input = $(e.target);
            var searchTerm = $input.val().toLowerCase();
            var $dropdown = $input.closest('td').find('.product-dropdown');
            
            if (searchTerm.length < 1 && this.products.length === 0) {
                this.loadProducts();
                return;
            }

            var filtered = this.products.filter(function (p) {
                return p.name.toLowerCase().includes(searchTerm) || 
                       (p.default_code && p.default_code.toLowerCase().includes(searchTerm));
            }).slice(0, 10);

            var html = filtered.map(function (p) {
                return '<div class="product-option" data-id="' + p.id + '" data-price="' + p.list_price + '">' +
                       '<strong>' + p.name + '</strong>' +
                       (p.default_code ? ' <span class="text-muted">[' + p.default_code + ']</span>' : '') +
                       ' <span class="float-end">€' + p.list_price.toFixed(2) + '</span>' +
                       '</div>';
            }).join('');

            $dropdown.html(html || '<div class="p-2 text-muted">No products found</div>').show();
        },

        selectProduct: function (e) {
            var $option = $(e.target).closest('.product-option');
            var $tr = $option.closest('tr');
            var $input = $tr.find('.product-search');
            
            $input.val($option.find('strong').text());
            $tr.data('product-id', $option.data('id'));
            $tr.find('.price-input').val($option.data('price')).trigger('change');
            $option.closest('.product-dropdown').hide();
            this.updateTotal();
        },

        addLine: function () {
            var lineId = this.lineCounter++;
            var $tbody = this.$('#order-lines-body');
            
            var $tr = $('<tr data-line-id="' + lineId + '">');
            
            $tr.html(
                '<td class="position-relative">' +
                    '<input type="text" class="form-control product-search" placeholder="Search product..." autocomplete="off"/>' +
                    '<div class="product-dropdown position-absolute w-100 bg-white border rounded shadow-sm" style="z-index:100;max-height:200px;overflow-y:auto;display:none;"></div>' +
                '</td>' +
                '<td><input type="number" class="form-control price-input text-end" value="0.00" step="0.01" min="0"/></td>' +
                '<td><input type="number" class="form-control quantity-input text-end" value="1" min="1"/></td>' +
                '<td class="text-end fw-medium line-subtotal">€0.00</td>' +
                '<td class="text-center"><button type="button" class="btn btn-sm btn-outline-danger remove-line-btn"><i class="fa fa-times"></i></button></td>'
            );
            
            $tbody.append($tr);
            
            var self = this;
            var $input = $tr.find('.product-search');
            var $dropdown = $tr.find('.product-dropdown');
            
            $input.on('focus', function () {
                if (self.products.length === 0) self.loadProducts();
                $dropdown.show();
            });
            
            $(document).on('click', function (e) {
                if (!$(e.target).closest('.product-search, .product-dropdown').length) {
                    $dropdown.hide();
                }
            });
        },

        updateSubtotal: function (e) {
            var $tr = $(e.target).closest('tr');
            var price = parseFloat($tr.find('.price-input').val()) || 0;
            var qty = parseFloat($tr.find('.quantity-input').val()) || 0;
            var subtotal = price * qty;
            $tr.find('.line-subtotal').text('€' + subtotal.toFixed(2));
            this.updateTotal();
        },

        updateTotal: function () {
            var total = 0;
            this.$('#order-lines-body tr').each(function () {
                var $tr = $(this);
                var price = parseFloat($tr.find('.price-input').val()) || 0;
                var qty = parseFloat($tr.find('.quantity-input').val()) || 0;
                total += price * qty;
            });
            this.$('#order-total').text('€' + total.toFixed(2));
        },

        removeLine: function (e) {
            var $tr = $(e.target).closest('tr');
            var $tbody = this.$('#order-lines-body');
            if ($tbody.find('tr').length > 1) {
                $tr.remove();
                this.updateTotal();
            } else {
                this.clearLine($tr);
            }
        },

        clearLine: function ($tr) {
            $tr.data('product-id', null);
            $tr.find('.product-search').val('');
            $tr.find('.price-input').val('0.00');
            $tr.find('.quantity-input').val('1');
            $tr.find('.line-subtotal').text('€0.00');
            this.updateTotal();
        },

        toggleSelectAll: function (e) {
            var checked = $(e.target).prop('checked');
            this.$('.order-checkbox').prop('checked', checked).trigger('change');
        },

        updateSubmitButton: function () {
            var checked = this.$('.order-checkbox:checked').length;
            this.$('#submit-selected-btn').prop('disabled', checked === 0);
        },

        beforeSubmit: function (e) {
            if (this.$el.attr('id') !== 'order-form') {
                return true;
            }

            e.preventDefault();

            var lines = [];
            this.$('#order-lines-body tr').each(function () {
                var $tr = $(this);
                var productId = $tr.data('product-id');
                if (productId) {
                    lines.push({
                        product_id: productId,
                        price: $tr.find('.price-input').val(),
                        quantity: $tr.find('.quantity-input').val(),
                    });
                }
            });

            if (lines.length === 0) {
                alert('Please add at least one product.');
                return false;
            }

            this.$('#order_lines').val(JSON.stringify(lines));

            var form = this.$el[0];
            form.submit();
            return true;
        },
    });

    return publicWidget;
});
