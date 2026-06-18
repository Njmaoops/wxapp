Component({
  properties: {
    item: {
      type: Object,
      value: {}
    },
    quantity: {
      type: Number,
      value: 0
    }
  },

  methods: {
    noop() {},

    onAddTap() {
      this.triggerEvent('onAdd', { item: this.data.item });
    },

    onDecrease() {
      this.triggerEvent('onDecrease', { item: this.data.item });
    },

    onCardTap() {
      this.triggerEvent('onCardTap', { item: this.data.item });
    }
  }
});
