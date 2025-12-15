/**
 * GraphQL mutations.
 */
import { gql } from '@apollo/client';

export const CREATE_PURCHASE = gql`
  mutation CreatePurchase($input: CreatePurchaseInput!) {
    createPurchase(input: $input) {
      purchase {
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
  }
`;

export const PROCESS_PAYMENT = gql`
  mutation ProcessPayment($input: ProcessPaymentInput!) {
    processPayment(input: $input) {
      payment {
        id
        amount
        status
        createdAt
        installment {
          id
          status
        }
      }
    }
  }
`;

export const RETRY_PAYMENT = gql`
  mutation RetryPayment($input: RetryPaymentInput!) {
    retryPayment(input: $input) {
      payment {
        id
        amount
        status
        createdAt
      }
    }
  }
`;

