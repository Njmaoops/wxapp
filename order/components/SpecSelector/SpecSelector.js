Component({
  properties: {
    show: {
      type: Boolean,
      value: false
    },
    product: {
      type: Object,
      value: null
    }
  },

  data: {
    selectedSpecIndex: 0,
    quantity: 1
  },

  observers: {
    'show': function(show) {
      if (show) {
        this.setData({
          selectedSpecIndex: 0,
          quantity: 1
        });
      }
    }
  },

  methods: {
    noop() {},

    onClose() {
      this.triggerEvent('onClose');
    },

    onSpecSelect(e) {
      const index = e.currentTarget.dataset.index;
      this.setData({ selectedSpecIndex: index });
    },

    onIncrease() {
      this.setData({ quantity: this.data.quantity + 1 });
    },

    onDecrease() {
      if (this.data.quantity > 1) {
        this.setData({ quantity: this.data.quantity - 1 });
      }
    },

    onAddToCart() {
      const spec = this.data.product.specs[this.data.selectedSpecIndex];
      this.triggerEvent('onAdd', {
        product: this.data.product,
        specName: spec.name,
        quantity: this.data.quantity
      });
    }
  }
});
