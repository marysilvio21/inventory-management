<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="card budget-card">
      <div class="card-header">
        <h3 class="card-title">{{ t('restocking.budgetLabel') }}</h3>
      </div>
      <div class="budget-body">
        <div class="budget-readout">{{ currencySymbol }}{{ formatNumber(budget) }}</div>
        <input
          type="range"
          min="1000"
          max="50000"
          step="500"
          v-model.number="budget"
          class="budget-slider"
        />
        <div class="slider-bounds">
          <span>{{ currencySymbol }}1,000</span>
          <span>{{ currencySymbol }}50,000</span>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">{{ t('restocking.recommendationsTitle') }}</h3>
      </div>

      <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
      <div v-else-if="error" class="error">{{ error }}</div>
      <div v-else>
        <div v-if="recommendations.length === 0" class="empty-state">
          {{ t('restocking.increaseBudget') }}
        </div>
        <div v-else>
          <div class="table-container">
            <table class="recommendations-table">
              <thead>
                <tr>
                  <th class="col-sku">{{ t('restocking.table.sku') }}</th>
                  <th class="col-name">{{ t('restocking.table.itemName') }}</th>
                  <th class="col-trend">{{ t('restocking.table.trend') }}</th>
                  <th class="col-qty">{{ t('restocking.table.quantity') }}</th>
                  <th class="col-cost">{{ t('restocking.table.unitCost') }}</th>
                  <th class="col-total">{{ t('restocking.table.lineTotal') }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="rec in recommendations" :key="rec.sku">
                  <td class="col-sku"><strong>{{ rec.sku }}</strong></td>
                  <td class="col-name">{{ rec.name }}</td>
                  <td class="col-trend">
                    <span :class="['badge', rec.trend]">
                      {{ t(`trends.${rec.trend}`) }}
                    </span>
                  </td>
                  <td class="col-qty">{{ formatNumber(rec.recommended_quantity) }}</td>
                  <td class="col-cost">{{ currencySymbol }}{{ rec.unit_cost.toFixed(2) }}</td>
                  <td class="col-total"><strong>{{ currencySymbol }}{{ formatNumber(rec.line_total) }}</strong></td>
                </tr>
              </tbody>
            </table>
          </div>

          <div class="summary-row">
            <div class="summary-stat">
              <div class="label">{{ t('restocking.totalCost') }}</div>
              <div class="value">{{ currencySymbol }}{{ formatNumber(totalCost) }}</div>
            </div>
            <div class="summary-stat">
              <div class="label">{{ t('restocking.remainingBudget') }}</div>
              <div class="value">{{ currencySymbol }}{{ formatNumber(remainingBudget) }}</div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <button
      class="btn-primary"
      :disabled="recommendations.length === 0 || placing"
      @click="placeOrder"
    >
      {{ placing ? t('restocking.placing') : t('restocking.placeOrder') }}
    </button>

    <div v-if="feedbackMessage" :class="['toast', feedbackType]">
      {{ feedbackMessage }}
    </div>
  </div>
</template>

<script>
import { ref, watch, onMounted, computed } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency } = useI18n()

    const budget = ref(5000)
    const recommendations = ref([])
    const totalCost = ref(0)
    const remainingBudget = ref(0)
    const loading = ref(false)
    const placing = ref(false)
    const error = ref(null)
    const feedbackMessage = ref('')
    const feedbackType = ref('')

    const currencySymbol = computed(() => {
      return currentCurrency.value === 'JPY' ? '¥' : '$'
    })

    const formatNumber = (n) => {
      return Number(n).toLocaleString()
    }

    const loadRecommendations = async () => {
      loading.value = true
      error.value = null
      try {
        const data = await api.getRestockingRecommendations(budget.value)
        recommendations.value = data.recommendations
        totalCost.value = data.total_cost
        remainingBudget.value = data.remaining_budget
      } catch (err) {
        error.value = t('common.error')
        console.error(err)
      } finally {
        loading.value = false
      }
    }

    let timer = null
    watch(budget, () => {
      clearTimeout(timer)
      timer = setTimeout(loadRecommendations, 200)
    })

    const placeOrder = async () => {
      placing.value = true
      try {
        const orderData = {
          items: recommendations.value.map(r => ({
            sku: r.sku,
            name: r.name,
            quantity: r.recommended_quantity,
            unit_cost: r.unit_cost
          }))
        }
        const order = await api.createOrder(orderData)
        feedbackMessage.value = t('restocking.orderPlaced', {
          orderNumber: order.order_number,
          days: order.lead_time_days
        })
        feedbackType.value = 'success'
        setTimeout(() => {
          feedbackMessage.value = ''
        }, 4000)
        loadRecommendations()
      } catch (err) {
        feedbackMessage.value = t('restocking.orderFailed')
        feedbackType.value = 'error'
        console.error(err)
      } finally {
        placing.value = false
      }
    }

    onMounted(loadRecommendations)

    return {
      t,
      budget,
      recommendations,
      totalCost,
      remainingBudget,
      loading,
      placing,
      error,
      feedbackMessage,
      feedbackType,
      currencySymbol,
      formatNumber,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-card .budget-body {
  padding: 1.5rem;
}

.budget-readout {
  font-size: 2rem;
  font-weight: 700;
  color: #0f172a;
  margin-bottom: 1rem;
}

.budget-slider {
  width: 100%;
  appearance: none;
  -webkit-appearance: none;
  height: 6px;
  border-radius: 3px;
  background: #e2e8f0;
  outline: none;
  cursor: pointer;
}

.budget-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #0f172a;
  cursor: pointer;
  border: 2px solid white;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.2);
}

.budget-slider::-moz-range-thumb {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #0f172a;
  cursor: pointer;
  border: 2px solid white;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.2);
}

.slider-bounds {
  display: flex;
  justify-content: space-between;
  font-size: 0.813rem;
  color: #64748b;
  margin-top: 0.5rem;
}

.recommendations-table {
  table-layout: fixed;
  width: 100%;
}

.col-sku {
  width: 120px;
}

.col-name {
  width: auto;
}

.col-trend {
  width: 120px;
}

.col-qty {
  width: 110px;
}

.col-cost {
  width: 110px;
}

.col-total {
  width: 120px;
}

.summary-row {
  display: flex;
  justify-content: flex-end;
  gap: 2rem;
  padding: 1rem 1.5rem 1.5rem;
  border-top: 1px solid #f1f5f9;
}

.summary-stat .label {
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #64748b;
  margin-bottom: 0.25rem;
}

.summary-stat .value {
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
}

.btn-primary {
  display: inline-block;
  background: #0f172a;
  color: white;
  padding: 0.75rem 1.5rem;
  border: none;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 500;
  cursor: pointer;
  margin-top: 1.5rem;
  transition: background 0.2s;
}

.btn-primary:hover:not(:disabled) {
  background: #1e293b;
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.toast {
  position: fixed;
  bottom: 2rem;
  right: 2rem;
  padding: 1rem 1.5rem;
  border-radius: 8px;
  font-size: 0.875rem;
  font-weight: 500;
  z-index: 1000;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  max-width: 400px;
}

.toast.success {
  background: #d1fae5;
  color: #059669;
}

.toast.error {
  background: #fee2e2;
  color: #dc2626;
}

.empty-state {
  padding: 3rem 1rem;
  text-align: center;
  color: #64748b;
}
</style>
