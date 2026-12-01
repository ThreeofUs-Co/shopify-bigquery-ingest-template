# https://shopify.dev/docs/api/admin-graphql/2023-10/objects/product

products_query = """
query {
  products(query: "status:active") {
    edges {
      node {
        id
        title
        bodyHtml: descriptionHtml
        vendor
        productType
        createdAt
        handle
        updatedAt
        tags
        variants {
          edges {
            node {
              id
              title
              price
              sku
              inventoryQuantity
            }
          }
        }
      }
    }
  }
}
"""
