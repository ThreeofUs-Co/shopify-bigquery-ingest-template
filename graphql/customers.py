# https://shopify.dev/docs/api/admin-graphql/2023-10/objects/customer

customers_query = """
query {
  customers {
    edges {
      node {
        id
        email
        defaultPhoneNumber {
          phoneNumber
        }
        defaultAddress {
          zip
          countryCodeV2
          phone
        }
        emailMarketingConsent {
          consentUpdatedAt
          marketingOptInLevel
          marketingState
        }
        createdAt
        updatedAt
        firstName
        lastName
        numberOfOrders
        amountSpent {
          amount
          currencyCode
        }
        lastOrder {
          id
        }
        tags
      }
    }
  }
}
"""
