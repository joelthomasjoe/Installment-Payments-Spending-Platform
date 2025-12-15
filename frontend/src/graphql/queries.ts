/**
 * GraphQL queries.
 */
import { gql } from '@apollo/client';

export const GET_DASHBOARD = gql`
  query GetDashboard($userId: Int!) {
    dashboard(userId: $userId) {
      totalPurchases
      totalSpent
      upcomingPayments {
        id
        amount
        dueDate
        status
        purchase {
          id
          description
          totalAmount
        }
      }
      recentPurchases {
        id
        description
        totalAmount
        installmentCount
        createdAt
      }
    }
  }
`;

export const GET_PURCHASES = gql`
  query GetPurchases($userId: Int) {
    purchases(userId: $userId) {
      id
      description
      totalAmount
      installmentCount
      createdAt
      installments {
        id
        amount
        dueDate
        status
        sequenceNumber
      }
    }
  }
`;

export const GET_PAYMENTS = gql`
  query GetPayments($userId: Int) {
    payments(userId: $userId) {
      id
      amount
      status
      createdAt
      installment {
        id
        purchase {
          description
        }
      }
    }
  }
`;

export const GET_USER = gql`
  query GetUser($id: Int!) {
    user(id: $id) {
      id
      email
      name
    }
  }
`;

