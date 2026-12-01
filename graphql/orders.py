# https://shopify.dev/docs/api/admin-graphql/2024-01/objects/Order

orders_query = """
query {
  orders {
    edges {
      node {
        id
        createdAt
        currencyCode
        displayFinancialStatus
        displayFulfillmentStatus
        cancelledAt
        tags
        sourceName
        totalPriceSet {
          shopMoney {
            amount
          }
        }
        subtotalPriceSet {
          shopMoney {
            amount
          }
        }
        totalDiscountsSet {
          shopMoney {
            amount
          }
        }
        totalShippingPriceSet {
          shopMoney {
            amount
          }
        }
        totalRefundedSet {
          shopMoney {
            amount
          }
        }
        totalTaxSet {
          shopMoney {
            amount
          }
        }
        customer {
          id
        }
        lineItems {
          edges {
            node {
              id
              title
              quantity
              originalUnitPriceSet {
                shopMoney {
                  amount
                }
              }
              discountedUnitPriceSet {
                shopMoney {
                  amount
                }
              }
              discountedTotalSet {
                shopMoney {
                  amount
                }
              }
              variant {
                id
                title
                sku
                product {
                  id
                  title
                  productType
                  vendor
                }
              }
            }
          }
        }
      }
    }
  }
}
"""
