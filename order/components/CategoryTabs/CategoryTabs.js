Component({
  properties: {
    categories: {
      type: Array,
      value: []
    },
    selectedId: {
      type: String,
      value: ''
    }
  },

  methods: {
    onTabTap(e) {
      const id = e.currentTarget.dataset.id;
      this.triggerEvent('onChange', { id });
    }
  }
});